"""bench/nd_twoproc.py: the second NPU server is the first one's exact command with only the port changed."""
from bench import board
from bench import nd_twoproc as T


def test_second_server_command_differs_only_in_the_port():
    model = next(iter(board.CANDIDATES))
    a = board.lane_command("npu", model, nd_env=["GGML_HEXAGON_NHVX=1"])
    b = T.command2(model, nd_env=["GGML_HEXAGON_NHVX=1"])
    assert "--port 8084" in b and "--port 8080" not in b
    assert b.replace("--port 8084", "--port 8080") == a
    assert "-np 1" in b and "--cache-ram 0" in b and "GGML_HEXAGON_NHVX=1" in b and "--device HTP0" in b


def test_port_is_free_of_every_other_lane():
    assert T.PORT2 not in board.LANE_PORT.values() and T.PORT2 != 8082


def test_command2_takes_another_package_and_keeps_port_8084():
    from bench import nd_twoproc as T
    pkg = "/data/local/tmp/llm/nd_m3/master-9a278b02b"
    c = T.command2("Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", pkg=pkg)
    assert f"cd {pkg} && " in c and f"LD_LIBRARY_PATH={pkg}/lib" in c and "--port 8084" in c and "--port 8080" not in c
    assert T.command2("Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf") == T.command2("Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", pkg=T.board.DEVICE_PKG)
