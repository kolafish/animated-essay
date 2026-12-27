"""Play the episode locally and audition built-in voices for each role."""

import argparse
import asyncio
import json
import re
import webbrowser
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import aiohttp
import edge_tts
from edge_tts.exceptions import EdgeTTSException
from timeline import CUES
from timing import OUTPUT_SECONDS, to_output

EP = Path(__file__).resolve().parents[1]
ACTORS = {"mom": "zh-CN-liaoning-XiaobeiNeural", "boy": "zh-CN-YunxiaNeural"}
VOICES = {
    "mom": {
        "zh-CN-liaoning-XiaobeiNeural": "晓北 · 辽宁",
        "zh-CN-XiaoyiNeural": "晓伊",
        "zh-CN-XiaoxiaoNeural": "晓晓",
    },
    "boy": {"zh-CN-YunxiaNeural": "云夏"},
}
# Take 07 keeps the original 07b through Lifemem and adds Yunxia’s “App”.
# The line buttons play the original takes. Time labels follow the final mix.
READINGS = {
    "zh-CN-YunxiaNeural": {
        1: (-5, "海马捲捲，是什么？"),
        4: (-16, "你看啊。"),
        5: (-7, "一开始，是那个写小说的网站，"),
        6: (-10, "然后是写回忆录的小程序；"),
        7: (0, "然后又是，Lifemem，app。"),
        8: (3, "今天，又，冒出来一个海马捲捲。"),
        9: (-15, "你能不能……坚持一下啊？"),
        10: (-23, "不要这么，半途而废。"),
    },
    "zh-CN-liaoning-XiaobeiNeural": {
        2: (2, "你是怎么知道海马捲捲的？！"),
        3: (-5, "你又，偷看我手机了？"),
        11: (-16, "其实，"),
        12: (-3, "还有一个，更～新的呢。"),
        13: (7, "我开始做一个，视频版的生活小剧场了！"),
    },
    "zh-CN-XiaoyiNeural": {
        2: (4, "你是……怎么知道海马捲捲的？"),
        3: (-5, "你又，偷看我手机了？"),
        11: (-13, "其实……"),
        12: (-3, "还有一个，更～新的呢。"),
        13: (7, "我开始做一个，视频版的生活小剧场了！"),
    },
    "zh-CN-XiaoxiaoNeural": {
        2: (-3, "你是怎么知道，海马捲捲的？"),
        3: (-5, "你又偷看我手机了？"),
        11: (-14, "其实……"),
        12: (0, "还有一个……更～新的呢。"),
        13: (1, "我开始做一个……视频版的生活小剧场了。"),
    },
}
RATES = tuple(READINGS[ACTORS[role]][i][0] for i, (_, _, role, _) in enumerate(CUES, 1))
TAKES = {i: READINGS[ACTORS[role]][i][1] for i, (_, _, role, _) in enumerate(CUES, 1)}
SCRIPT = [
    {
        "index": i,
        "role": role,
        "text": line,
        "start": round(to_output(start), 3),
        "rate": RATES[i - 1],
        "rates": {voice: READINGS[voice][i][0] for voice in VOICES[role]},
    }
    for i, (start, _, role, line) in enumerate(CUES, 1)
]
ROUTES = {
    f"/line/{i}": EP / "audio" / "lines" / f"{i:02d}.wav"
    for i in range(1, len(CUES) + 1)
}
ROUTES["/episode.wav"] = EP / "audio" / "mix.wav"
ROUTES["/duo.png"] = EP.parents[1] / "assets" / "portraits" / "renders" / "duo.png"
ROUTES["/audition/xiaobei"] = EP / "audio" / "试戏" / "晓北和云夏.mp3"
ROUTES["/audition/xiaoyi"] = EP / "audio" / "试戏" / "晓伊和云夏.mp3"
MEDIA = {".png": "image/png", ".mp3": "audio/mpeg", ".wav": "audio/wav"}


def page():
    """Add the editor settings only when served by the local launcher."""
    html = (EP / "source" / "reading_desk.html").read_text(encoding="utf-8")
    config = {
        "seconds": round(OUTPUT_SECONDS, 3),
        "lines": SCRIPT,
        "defaults": ACTORS,
        "voices": VOICES,
    }
    payload = json.dumps(config, ensure_ascii=False).replace("<", "\\u003c")
    tag = '<script id="editor" type="application/json">'
    return html.replace(tag + "</script>", tag + payload + "</script>", 1)


async def speak(role, text, rate, voice=None):
    if voice is None:
        voice = ACTORS[role]
    if voice not in VOICES[role]:
        raise ValueError("Unknown voice for this role")
    for i, (_, _, r, line) in enumerate(CUES, 1):
        if r == role and text == line:
            text = TAKES[i] if voice == ACTORS[role] else READINGS[voice][i][1]
            break
    data = bytearray()
    request = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%")
    async for message in request.stream():
        if message["type"] == "audio":
            data.extend(message["data"])
    if not data:
        raise RuntimeError("Empty audio")
    return bytes(data)


class Desk(BaseHTTPRequestHandler):
    def send_data(self, data, mime):
        total = len(data)
        section = re.fullmatch(
            r"bytes=([0-9]+)-([0-9]*)", self.headers.get("Range", "")
        )
        if section and mime.startswith("audio/"):
            first = int(section[1])
            last = min(total - 1, int(section[2]) if section[2] else total - 1)
            if first > last:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {first}-{last}/{total}")
            data = data[first : last + 1]
        else:
            self.send_response(200)
        if mime.startswith("audio/"):
            self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        # Switching lines can close the previous audio request mid-stream.
        with suppress(BrokenPipeError, ConnectionResetError):
            self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        if self.path == "/":
            return self.send_data(page().encode(), "text/html; charset=utf-8")
        path = ROUTES.get(self.path)
        if not path or not path.is_file():
            return self.send_error(404)
        self.send_data(path.read_bytes(), MEDIA[path.suffix])

    def do_POST(self):
        if (
            self.path != "/speak"
            or self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") != "http://" + self.server.address
        ):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (
                not 1 <= size <= 8192
                or self.headers.get_content_type() != "application/json"
            ):
                raise ValueError()
            req = json.loads(self.rfile.read(size))
            role, words, rate = req["role"], req["text"].strip(), int(req["rate"])
            voice = req.get("voice", ACTORS[role])
            if (
                role not in ACTORS
                or voice not in VOICES[role]
                or not 1 <= len(words) <= 600
                or not -25 <= rate <= 25
            ):
                raise ValueError()
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.send_error(400)
        try:
            data = asyncio.run(
                asyncio.wait_for(speak(role, words, rate, voice), timeout=60)
            )
        except (
            OSError,
            TimeoutError,
            RuntimeError,
            ValueError,
            EdgeTTSException,
            aiohttp.ClientError,
        ) as err:
            self.log_error("Speech service unavailable (%s)", type(err).__name__)
            return self.send_error(502)
        self.send_data(data, "audio/mpeg")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no-open", action="store_true")
    params = p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Desk) as server:
        server.address = f"127.0.0.1:{server.server_port}"
        url = f"http://{server.address}/"
        print(url, flush=True)
        if not params.no_open:
            webbrowser.open(url)
        print("关闭此窗口或按 Ctrl+C 即可停止配音台。")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
