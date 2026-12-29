"""Check the committed hello workspace with the pinned development host."""
from contextlib import closing
from http.client import HTTPConnection
import os
from pathlib import Path
import select
import socket
import subprocess
import unittest

REVISION = "876c72418f3b0582e2b1c146bb2d6268c131a7cc"
HELLO = Path(__file__).resolve().parents[1] / "examples/hello"
IP = "127.0.0.1"


class Hello(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = Path(os.environ["TERNLO_ROOT"]).resolve()
        git = ["git", "-C", host]
        if subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() != REVISION:
            raise RuntimeError(f"Expected Ternlo at {REVISION}")
        subprocess.run([*git, "diff", "--exit-code", "--quiet", "HEAD"], check=True)
        cls.launcher = host / "compiler/bin/ternlo-http-dev"

    def test_occupied_port(self):
        with socket.socket() as busy:
            busy.bind((IP, 0))
            busy.listen()
            port = busy.getsockname()[1]
            result = subprocess.run([self.launcher, HELLO, str(port)], input=b"",
                                    capture_output=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"eaddrinuse", result.stderr)
            self.assertNotIn(b"http://", result.stdout)

    def test_lifecycle(self):
        with subprocess.Popen([self.launcher, HELLO], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 20)[0], "startup timeout")
                line = child.stdout.readline()
                self.assertRegex(line, rb"^http://127[.]0[.]0[.]1:[0-9]+\n\Z")
                port = int(line.rsplit(b":", 1)[1])
                # The pinned host closes malformed requests before dispatch.
                # A subsequent good request must still get the single slot.
                for bad in (b"Missing-Colon", b"Bad Name: x", b"HOST: 127.0.0.1"):
                    with self.subTest(header=bad), socket.create_connection((IP, port), timeout=5) as client:
                        client.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n" + bad + b"\r\n\r\n")
                        self.assertEqual(client.recv(1), b"")
                for path, status, body in [("/", 200, b"Hello from Ternlo-Web!"),
                                           ("/other", 400, b"")]:
                    with closing(HTTPConnection(IP, port, timeout=5)) as conn:
                        conn.request("GET", path)
                        response = conn.getresponse()
                        self.assertEqual(response.status, status)
                        if status == 200:
                            self.assertEqual(response.getheader("Content-Type"),
                                             "text/plain; charset=utf-8")
                        self.assertEqual(response.read(4097), body)
                child.stdin.write(b"stop\n")
                child.stdin.flush()
                self.assertEqual(child.wait(timeout=5), 0)
            finally:
                if child.poll() is None:
                    child.kill()

        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((IP, port))
            probe.listen()


if __name__ == "__main__":
    unittest.main()
