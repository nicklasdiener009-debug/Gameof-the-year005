"""A stand-in for llama-server: answers with what a script says, for trying the real OpenCode without a model."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def serve(answers, seen):
    """answers: a list, each a text or (tool, arguments). Each request that offers tools takes the next one."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *words):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def do_POST(self):
            asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            answer = "A title"
            if asked.get("tools"):
                seen.append(asked)
                answer = answers.pop(0) if answers else "Done."
            if isinstance(answer, str):
                delta, end = {"content": answer}, "stop"
            else:
                call = {"name": answer[0], "arguments": json.dumps(answer[1])}
                delta, end = {"tool_calls": [{"index": 0, "id": f"c{len(seen)}", "type": "function",
                                              "function": call}]}, "tool_calls"
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for choice in ({"index": 0, "delta": {"role": "assistant", **delta}}, {"index": 0, "delta": {}, "finish_reason": end}):
                part = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "qwen", "choices": [choice]}
                self.wfile.write(f"data: {json.dumps(part)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)
