"""A mailbox for the demo: takes e-mail from Alertmanager and keeps it in one file. It sends nothing on.   python mailbox.py"""
import json, os, socketserver, sys
from email import message_from_bytes, policy
FILE = os.environ.get("MAILBOX", "/tmp/mailbox.jsonl")
class Mail(socketserver.StreamRequestHandler):
    def handle(self):
        say = lambda s: self.wfile.write(s.encode() + b"\r\n"); say("220 mailbox"); to = []
        while line := self.rfile.readline():
            w = line.decode().strip(); u = w.upper()
            if u.startswith("RCPT"): to.append(w[w.index("<") + 1:w.index(">")]); say("250 ok")
            elif u == "DATA":
                say("354 go on"); body = b""
                while (l := self.rfile.readline()) != b".\r\n": body += l[1:] if l.startswith(b"..") else l
                m = message_from_bytes(body, policy=policy.default); text = m.get_body(("plain",)).get_content()
                with open(FILE, "a") as f: f.write(json.dumps(dict(to=to, subject=m["subject"], text=text)) + "\n")
                to = []; say("250 kept")
            elif u == "QUIT": say("221 bye"); return
            else: say("250 ok")
class Server(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
if __name__ == "__main__": Server(("0.0.0.0", int(os.environ.get("MAIL_PORT", "2525"))), Mail).serve_forever()
