// M9-S101 v2 runner (S, 21 Nov): LiteRT-LM Android 0.17.1 (Java API, run with app_process, no app) on a vendor NPU.
// Same call list and row format as bench/nd_litert_runner.c so bench.nd_litert / bench.nd_stats score it unchanged.
//
//   CLASSPATH=runner.jar app_process -Djava.library.path=<jni dir> /system/bin NdLiteRtNpu \
//       <model.litertlm> <npu dispatch lib dir> <calls.tsv> <out.jsonl> [max_output_pieces=60] [cache_dir]
//
// One fresh Session per call (no state carried), greedy (top-k 1, top-p 1, seed 0, as the C runner), no prompt template
// (Session API; prompts are sent as given). The Java Session API has no max-output setting, so the reply is streamed and
// the process is cancelled after max_output_pieces streamed pieces (one piece is one decode step's text).
// Record: tokens = [{"text": reply, "score": null}] (no per-token log-probabilities in this API) -> text-level only.
import com.google.ai.edge.litertlm.Backend;
import com.google.ai.edge.litertlm.Engine;
import com.google.ai.edge.litertlm.EngineConfig;
import com.google.ai.edge.litertlm.InputData;
import com.google.ai.edge.litertlm.ResponseCallback;
import com.google.ai.edge.litertlm.SamplerConfig;
import com.google.ai.edge.litertlm.Session;
import com.google.ai.edge.litertlm.SessionConfig;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Collections;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

public class NdLiteRtNpu {
    static String js(String s) {
        if (s == null) return "null";
        StringBuilder b = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            switch (c) {
                case '"': b.append("\\\""); break;
                case '\\': b.append("\\\\"); break;
                case '\n': b.append("\\n"); break;
                case '\r': b.append("\\r"); break;
                case '\t': b.append("\\t"); break;
                default: if (c < 0x20) b.append(String.format("\\u%04x", (int) c)); else b.append(c);
            }
        }
        return b.append('"').toString();
    }

    public static void main(String[] a) throws Exception {
        if (a.length < 4) {
            System.err.println("usage: NdLiteRtNpu model.litertlm npu_lib_dir calls.tsv out.jsonl [max_pieces] [cache_dir]");
            System.exit(2);
        }
        String model = a[0], npuDir = a[1], calls = a[2], outp = a[3];
        int maxPieces = a.length > 4 ? Integer.parseInt(a[4]) : 60;
        String cache = a.length > 5 ? a[5] : null;
        long t0 = System.nanoTime();
        // runner2 (S, 22 Nov, for non-Qualcomm phones): ND_BACKEND=google_tensor selects LiteRT-LM's Google Tensor backend
        // (Backend.GOOGLE_TENSOR, no library folder); anything else, or unset, is the vendor-NPU backend exactly as before.
        boolean tensor = "google_tensor".equals(System.getenv("ND_BACKEND"));
        Backend backend = tensor ? new Backend.GOOGLE_TENSOR() : new Backend.NPU(npuDir);
        EngineConfig ec = new EngineConfig(model, backend, null, null, null, null, cache);
        Engine engine = new Engine(ec);
        engine.initialize();
        if (tensor) {
            System.err.printf("NdLiteRtNpu: engine %s backend=google_tensor loaded in %.0f ms, max_pieces=%d%n",
                    model, (System.nanoTime() - t0) / 1e6, maxPieces);
        } else {
            System.err.printf("NdLiteRtNpu: engine %s backend=npu(%s) loaded in %.0f ms, max_pieces=%d%n",
                    model, npuDir, (System.nanoTime() - t0) / 1e6, maxPieces);
        }
        SessionConfig sc = new SessionConfig(new SamplerConfig(1, 1.0, 1.0, 0), null);
        int n = 0;
        try (BufferedReader in = new BufferedReader(new FileReader(calls));
             PrintWriter out = new PrintWriter(new FileWriter(outp, true))) {
            String line;
            while ((line = in.readLine()) != null) {
                String[] f = line.split("\t");
                if (f.length < 3) continue;
                String id = f[0], rep = f[1];
                String prompt = new String(Files.readAllBytes(Paths.get(f[2])), StandardCharsets.UTF_8);
                StringBuilder reply = new StringBuilder();
                AtomicInteger pieces = new AtomicInteger();
                AtomicReference<String> err = new AtomicReference<>();
                CountDownLatch done = new CountDownLatch(1);
                long c0 = System.nanoTime();
                String status = "ok";
                Session s = null;
                try {
                    s = engine.createSession(sc);
                    final Session ss = s;
                    s.generateContentStream(Collections.singletonList(new InputData.Text(prompt)), new ResponseCallback() {
                        @Override public void onNext(String t) {
                            synchronized (reply) { reply.append(t); }
                            if (pieces.incrementAndGet() >= maxPieces) {
                                try { ss.cancelProcess(); } catch (Throwable e) { /* already finishing */ }
                                done.countDown();
                            }
                        }
                        @Override public void onDone() { done.countDown(); }
                        @Override public void onError(Throwable e) {
                            if (pieces.get() < maxPieces) err.set(String.valueOf(e));   // a cancel after the cap is not an error
                            done.countDown();
                        }
                    });
                    if (!done.await(600, TimeUnit.SECONDS)) { status = "error"; err.set("timed out"); }
                    else if (err.get() != null) status = "error";
                } catch (Throwable e) {
                    status = "error"; err.set(String.valueOf(e));
                } finally {
                    if (s != null) try { s.close(); } catch (Throwable e) { /* ignore */ }
                }
                double ms = (System.nanoTime() - c0) / 1e6;
                String r; synchronized (reply) { r = reply.toString(); }
                out.printf("{\"id\":%s,\"rep\":%d,\"status\":\"%s\",\"reply\":%s,\"tokens\":[{\"text\":%s,\"score\":null}],"
                                + "\"pieces\":%d,\"latency_ms\":%.1f,\"backend\":\"npu\",\"runtime\":\"litertlm-android-0.17.1\",\"error\":%s}%n",
                        js(id), Integer.parseInt(rep), status, js(r), js(r), pieces.get(), ms, js(err.get()));
                out.flush();
                n++;
            }
        }
        System.err.printf("NdLiteRtNpu: %d calls%n", n);
        engine.close();
        System.exit(0);
    }
}
