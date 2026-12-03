#!/usr/bin/env python3
"""Local server for the invitation.

Same as `python3 -m http.server`, plus:
- answers byte-range requests, which iPhones need before they will play audio;
- does not serve hidden files and folders (names starting with a dot);
- fills in the link preview (the card Telegram shows under a link): the picture gets
  its full address, and a link with ?guest=Ilhom_aka gets "Aziz Ilhom aka" in the title.

Usage: python3 serve.py [port]      (default port 8765)
"""
import html
import io
import os
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RANGE = re.compile(r"bytes=(\d*)-(\d*)$")
HOST = re.compile(r"^[A-Za-z0-9.-]+(:\d+)?$")

# Link-preview texts. "lat" is what index.html already contains; "kir" replaces it for &lang=kir.
PREVIEW = {
    "lat": {
        "guest_title": "Aziz %s, sizga taklifnoma!",
        "image": "assets/og.jpg",
    },
    "kir": {
        "guest_title": "Азиз %s, сизга таклифнома!",
        "image": "assets/og-kir.jpg",
        "og:locale": "uz_UZ",
        "og:site_name": "Сардорбек ва Мухлисахон",
        "og:title": "Никоҳ оқшомига таклифнома",
        "og:description": "Сизни никоҳ оқшомимизга таклиф этамиз. 19-декабрь 2026, шанба, соат 18:00 · «Бахтиёр» банкет зали, Қибрай тумани, Олмазор.",
        "og:image:alt": "Сардорбек ва Мухлисахон — никоҳ оқшомига таклифнома, 19 декабрь 2026",
    },
}


def set_meta(page, prop, value):
    """Replace the content of one <meta property="..."> tag."""
    pattern = re.compile(r'(<meta property="%s" content=")[^"]*(")' % re.escape(prop))
    safe = html.escape(value, quote=True)
    return pattern.sub(lambda m: m.group(1) + safe + m.group(2), page, count=1)


def clean_guest(value):
    """Same clean-up the page itself does: underscores to spaces, no quotes or tags."""
    value = re.sub(r"_+", " ", value)
    value = re.sub(r'["“”«»<>]', "", value)
    return re.sub(r"\s+", " ", value).strip()[:48]


class Handler(SimpleHTTPRequestHandler):
    def origin(self):
        host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
        if not HOST.match(host):
            return None
        local = host.startswith(("localhost", "127.0.0.1"))
        proto = self.headers.get("X-Forwarded-Proto") or ("http" if local else "https")
        return ("https" if proto == "https" else "http") + "://" + host

    def send_page(self, path, query):
        with open(path, encoding="utf-8") as f:
            page = f.read()
        origin = self.origin()
        params = urllib.parse.parse_qs(query)
        guest = clean_guest(params.get("guest", [""])[0])
        lang = "kir" if re.match(r"(kir|cyr|kr)", params.get("lang", [""])[0], re.I) else "lat"
        texts = PREVIEW[lang]
        for prop, value in texts.items():
            if prop.startswith("og:"):
                page = set_meta(page, prop, value)
        if guest:
            page = set_meta(page, "og:title", texts["guest_title"] % guest)
        if origin:
            # Point the card at this server, whatever address index.html has written in it.
            page = set_meta(page, "og:image", origin + "/" + texts["image"])
            pairs = ([("guest", guest.replace(" ", "_"))] if guest else []) + ([("lang", "kir")] if lang == "kir" else [])
            url = origin + "/" + ("?" + urllib.parse.urlencode(pairs) if pairs else "")
            if 'property="og:url"' in page:
                page = set_meta(page, "og:url", url)
            else:
                page = page.replace('<meta property="og:type"', '<meta property="og:url" content="%s">\n<meta property="og:type"' % html.escape(url, quote=True), 1)
        elif lang == "kir":
            page = page.replace("assets/og.jpg", texts["image"], 1)
        body = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        return io.BytesIO(body)

    def send_head(self):
        self._remaining = None
        clean, _, query = self.path.partition("?")
        clean = clean.split("#", 1)[0]
        if any(part.startswith(".") for part in clean.split("/") if part):
            self.send_error(404, "Not found")
            return None
        if clean in ("/", "/index.html"):
            return self.send_page(os.path.join(os.getcwd(), "index.html"), query.split("#", 1)[0])
        if clean == "/favicon.ico":           # browsers ask for this name by default
            self.path = "/assets/favicon.png"

        header = self.headers.get("Range")
        path = self.translate_path(self.path)
        match = RANGE.match(header.strip()) if header else None
        if not match or not os.path.isfile(path) or match.group(1) == match.group(2) == "":
            return super().send_head()

        size = os.path.getsize(path)
        first, last = match.group(1), match.group(2)
        if first == "":                       # "bytes=-500": the last 500 bytes
            start = max(0, size - int(last))
            end = size - 1
        else:
            start = int(first)
            end = min(int(last), size - 1) if last else size - 1
        if start >= size or start > end:
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % size)
            self.end_headers()
            return None

        f = open(path, "rb")
        f.seek(start)
        self._remaining = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(self._remaining))
        self.send_header("Last-Modified", self.date_time_string(os.path.getmtime(path)))
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        remaining = self._remaining
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(64 * 1024, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def log_message(self, format, *args):
        # Also log who is asking, so a messenger's preview robot is easy to spot.
        headers = getattr(self, "headers", None)
        agent = headers.get("User-Agent", "-") if headers else "-"
        sys.stderr.write("[%s] %s | %s\n" % (self.log_date_time_string(), format % args, agent[:90]))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print("Serving the invitation on http://localhost:%d" % port)
    ThreadingHTTPServer(("", port), Handler).serve_forever()
