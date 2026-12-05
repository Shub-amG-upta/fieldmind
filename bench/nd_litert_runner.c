/* #60 / M9-S66: repeat runner for the LiteRT-LM C API (v0.19.1 c_api.zip), CPU or GPU backend.
 *
 *   nd_litert_runner <model.litertlm> <cpu|gpu> <calls.tsv> <out.jsonl> [max_output_tokens] [cache_dir|:nocache] [raw]
 *
 * calls.tsv: one call per line, "id<TAB>rep<TAB>prompt_file". The engine is created once; every call gets a fresh
 * session (no state carried between calls), greedy sampling (argmax), the model's own prompt template. One JSON line
 * per call, flushed at once: {"id","rep","status","reply","latency_ms","error"}. Laptop time is logged by the driver,
 * not here (the board clock is wrong).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "engine.h"

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
}

static char *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long len = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = malloc((size_t)len + 1);
    if (!buf || fread(buf, 1, (size_t)len, f) != (size_t)len) { fclose(f); free(buf); return NULL; }
    fclose(f);
    buf[len] = 0;
    *n = (size_t)len;
    return buf;
}

static void json_str(FILE *o, const char *s) {
    if (!s) { fputs("null", o); return; }
    fputc('"', o);
    for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
        switch (*p) {
            case '"': fputs("\\\"", o); break;
            case '\\': fputs("\\\\", o); break;
            case '\n': fputs("\\n", o); break;
            case '\r': fputs("\\r", o); break;
            case '\t': fputs("\\t", o); break;
            default:
                if (*p < 0x20) fprintf(o, "\\u%04x", *p); else fputc(*p, o);
        }
    }
    fputc('"', o);
}

#define CHECK(call) do { if ((call) != kLiteRtLmStatusOk) { \
    fprintf(stderr, "nd_litert_runner: %s failed: %s\n", #call, litert_lm_get_last_error_message()); return 2; } } while (0)

int main(int argc, char **argv) {
    if (argc < 5) {
        fprintf(stderr, "usage: %s model.litertlm cpu|gpu calls.tsv out.jsonl [max_output_tokens] [cache_dir]\n", argv[0]);
        return 1;
    }
    const char *model = argv[1], *backend = argv[2], *calls = argv[3], *outp = argv[4];
    int max_out = argc > 5 ? atoi(argv[5]) : 60;
    const char *cache = argc > 6 ? argv[6] : NULL;
    /* argv[7] "raw": prompts are already wrapped in the model's chat template (M9-S66 note 4: the LFM file carries none) */
    int raw = argc > 7 && strcmp(argv[7], "raw") == 0;

    litert_lm_set_min_log_level(kLiteRtLmLogSeverityWarning);
    LiteRtLmEngineSettings *es = NULL;
    CHECK(litert_lm_engine_settings_create(model, backend, NULL, NULL, &es));
    if (cache) CHECK(litert_lm_engine_settings_set_cache_dir(es, cache));
    /* NPU (S, 20 Nov): optional dispatch-library folder (libLiteRtDispatch_Qualcomm.so); unset = old behaviour */
    const char *ddir = getenv("ND_LITERT_DISPATCH_DIR");
    if (ddir && *ddir) CHECK(litert_lm_engine_settings_set_litert_dispatch_lib_dir(es, ddir));
    LiteRtLmEngine *eng = NULL;
    double t0 = now_ms();
    CHECK(litert_lm_engine_create(es, &eng));
    fprintf(stderr, "nd_litert_runner: engine %s backend=%s loaded in %.0f ms, max_output_tokens=%d\n",
            model, backend, now_ms() - t0, max_out);

    LiteRtLmSamplerParams *sp = NULL;
    /* The CPU sampler factory (runtime/components/sampler_factory.cc, CreateCpuSampler) builds only TOP_P; Greedy and
     * TopK return "UNIMPLEMENTED: Sampler type: N". Top-p with k = 1 keeps only the largest logit, i.e. argmax. */
    CHECK(litert_lm_sampler_params_create(kLiteRtLmSamplerTypeTopP, &sp));
    CHECK(litert_lm_sampler_params_set_top_k(sp, 1));
    CHECK(litert_lm_sampler_params_set_top_p(sp, 1.0f));
    CHECK(litert_lm_sampler_params_set_temperature(sp, 1.0f));
    CHECK(litert_lm_sampler_params_set_seed(sp, 0));
    LiteRtLmSessionConfig *sc = NULL;
    CHECK(litert_lm_session_config_create(&sc));
    CHECK(litert_lm_session_config_set_max_output_tokens(sc, max_out));
    CHECK(litert_lm_session_config_set_sampler_params(sc, sp));
    if (raw) CHECK(litert_lm_session_config_set_apply_prompt_template(sc, false));

    FILE *in = fopen(calls, "r");
    FILE *out = fopen(outp, "a");
    if (!in || !out) { fprintf(stderr, "nd_litert_runner: cannot open %s or %s\n", calls, outp); return 1; }
    char line[4096];
    int n = 0;
    while (fgets(line, sizeof line, in)) {
        line[strcspn(line, "\r\n")] = 0;
        char *id = strtok(line, "\t"), *rep = strtok(NULL, "\t"), *pf = strtok(NULL, "\t");
        if (!id || !rep || !pf) continue;
        size_t plen = 0;
        char *prompt = slurp(pf, &plen);
        const char *status = "ok", *err = NULL;
        char *reply = NULL;
        bool has_score = false;
        float score = 0.0f;
        double t = now_ms();
        double gen_ms = -1.0;
        LiteRtLmSession *ss = NULL;
        LiteRtLmInputData *inp = NULL;
        LiteRtLmResponses *rs = NULL;
        if (!prompt) {
            status = "error"; err = "prompt file unreadable";
        } else if (litert_lm_engine_create_session(eng, sc, &ss) != kLiteRtLmStatusOk ||
                   litert_lm_input_data_create(kLiteRtLmInputDataTypeText, prompt, plen, &inp) != kLiteRtLmStatusOk ||
                   litert_lm_session_generate_content(ss, (const LiteRtLmInputData *const *)&inp, 1, &rs) != kLiteRtLmStatusOk) {
            status = "error"; err = litert_lm_get_last_error_message();
        } else {
            const char *txt = NULL;
            if (litert_lm_responses_get_response_text_at(rs, 0, &txt) == kLiteRtLmStatusOk && txt) reply = strdup(txt);
            else { status = "error"; err = litert_lm_get_last_error_message(); }
            gen_ms = now_ms() - t;
            /* The generation's own score is 0 in v0.19.1, so the bit-level record is a text score: a second fresh
             * session reads the same prompt and scores the reply just generated (log-likelihood, one float). */
            LiteRtLmSession *s2 = NULL;
            LiteRtLmResponses *r2 = NULL;
            const char *tgt[1] = {reply};
            if (reply && litert_lm_engine_create_session(eng, sc, &s2) == kLiteRtLmStatusOk &&
                litert_lm_session_run_prefill(s2, (const LiteRtLmInputData *const *)&inp, 1) == kLiteRtLmStatusOk &&
                litert_lm_session_run_text_scoring(s2, tgt, 1, false, &r2) == kLiteRtLmStatusOk &&
                litert_lm_responses_has_score_at(r2, 0, &has_score) == kLiteRtLmStatusOk && has_score &&
                litert_lm_responses_get_score_at(r2, 0, &score) == kLiteRtLmStatusOk) {
                /* has_score stays true */
            } else {
                has_score = false;
                if (reply) fprintf(stderr, "nd_litert_runner: text score unavailable for %s/%s: %s\n", id, rep,
                                   litert_lm_get_last_error_message());
            }
            if (r2) litert_lm_responses_delete(r2);
            if (s2) litert_lm_session_delete(s2);
        }
        double ms = now_ms() - t;
        if (gen_ms < 0) gen_ms = ms;
        fprintf(out, "{\"id\":");
        json_str(out, id);
        fprintf(out, ",\"rep\":%d,\"status\":\"%s\",\"reply\":", atoi(rep), status);
        json_str(out, reply);
        /* "tokens": the finest record the C API gives (no per-token log-probabilities): the reply text and the
         * response score as an exact hex float, so bench.nd_stats hashes it like a llama.cpp token record. */
        if (reply) {
            fputs(",\"tokens\":[{\"text\":", out);
            json_str(out, reply);
            if (has_score) fprintf(out, ",\"score\":\"%a\"}]", (double)score); else fputs(",\"score\":null}]", out);
        } else {
            fputs(",\"tokens\":null", out);
        }
        fprintf(out, ",\"latency_ms\":%.1f,\"total_ms\":%.1f,\"backend\":", gen_ms, ms);
        json_str(out, backend);
        fprintf(out, ",\"error\":");
        json_str(out, err);
        fputs("}\n", out);
        fflush(out);
        if (rs) litert_lm_responses_delete(rs);
        if (inp) litert_lm_input_data_delete(inp);
        if (ss) litert_lm_session_delete(ss);
        litert_lm_clear_last_error();
        free(prompt);
        free(reply);
        n++;
    }
    fclose(in);
    fclose(out);
    fprintf(stderr, "nd_litert_runner: %d calls\n", n);
    litert_lm_session_config_delete(sc);
    litert_lm_sampler_params_delete(sp);
    litert_lm_engine_delete(eng);
    litert_lm_engine_settings_delete(es);
    return 0;
}
