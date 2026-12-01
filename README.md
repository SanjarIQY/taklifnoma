# Sardorbek va Muxlisaxon — taklifnoma

A static wedding-invitation page, published with GitHub Pages at

**https://sanjariqy.github.io/taklifnoma/**

No build step and no server code: every file here is served as it is.

## Files

- `index.html` — the invitation (all text, styles and scripts are in this one file)
- `kir/index.html` — the address for Cyrillic links; it only carries the Cyrillic preview card and sends people on to `index.html`
- `assets/` — illustrations, music, preview pictures and the tab icon
- `havola.html` — a helper that makes a personal link for each guest
- `og-card.html` — the page the preview pictures were made from
- `serve.py` — a small server for previewing on your own computer

## Personal links

Add the guest's name to the link with `?guest=`. Use `_` instead of spaces.

```
https://sanjariqy.github.io/taklifnoma/?guest=Ilhom_aka         →  Aziz Ilhom aka!   (Latin)
https://sanjariqy.github.io/taklifnoma/kir/?guest=Илҳом_ака     →  Азиз Илҳом ака!   (Cyrillic)
https://sanjariqy.github.io/taklifnoma/                         →  Aziz mehmon!
```

The easy way: open https://sanjariqy.github.io/taklifnoma/havola.html, choose the script, paste the guest list (one name per line) and copy the links. It handles spaces and special letters for you.

Adding `&lang=kir` to a normal link also opens the invitation in Cyrillic, but the card a messenger shows under the link is then the Latin one. Links through `kir/` get the Cyrillic card.

Every piece of text in `index.html` carries its Cyrillic version in a `data-kir="…"` attribute next to the Latin text. When you change a text, change both.

## Changing something

Edit the file, then publish:

```bash
git add -A && git commit -m "Update the invitation" && git push
```

The site updates a minute or two after the push.

- Date and time for the countdown: search for `2026-12-19T18:00:00+05:00` in `index.html`.
- Venue text and map links: search for `Baxtiyor`.
- Music: the music button plays `assets/music.mp3`. Replace that file to change the track (it must be a real MP3). Without the file the button plays a simple built-in melody.

## Link preview (Telegram and other messengers)

When the link is pasted in a chat, the messenger shows a card: the couple's names, a title, the date and venue, and a picture.

- The card is the same for every guest; the guest's name appears on the invitation itself.
- The picture's address is written in full in `index.html` (`og:image`) and in `kir/index.html`. If the site ever moves to another address, change it in both files.
- There are two pictures: `assets/og.jpg` (Latin) and `assets/og-kir.jpg` (Cyrillic). To remake them, open `og-card.html` (or `og-card.html?lang=kir`) at 600×315 and save a screenshot.
- Telegram remembers a preview. To refresh one after a change, send the link to the `@WebpageBot` bot in Telegram.

## Preview on your own computer

```bash
python3 serve.py
```

Then open `http://localhost:8765/?guest=Ilhom_aka`. Unlike the plain `python3 -m http.server`, `serve.py` answers the partial-file requests iPhones make before they play audio, and it fills in the preview card for whatever address it is reached at.
