# pendel-web

The website for Pendel, a calm log for GLP-1 medicines on iPhone. Static HTML and CSS, system fonts, no cookies, no analytics, no third-party scripts. English, German and Swedish.

## Build

```
python3 build.py
```

Text lives in `content.py`; templates, the CSS and the drawings (pendulum, Week Dial) in `build.py`. Output goes to `docs/`, which GitHub Pages serves from `main`. Always commit `docs/` after a build. The build fails if a page contains an em dash, an exclamation mark, a brand drug name or "nothing leaves".

## Domain (one setting)

`site.json`:

- `base_url`: the public root while there is no custom domain (`https://sorkila.github.io/pendel-web`).
- `custom_domain`: empty for now. Set it (for example `pendel.example`), run `python3 build.py`, commit. The build then writes `docs/CNAME`, and every canonical, hreflang, sitemap, robots and llms.txt URL and every internal link switches to the new domain. Then set the custom domain in the repo's Pages settings, add the DNS record, and turn on Enforce HTTPS once the certificate is issued.

## App Store link (at launch, about Jan 12)

The app id is `6846646392`: `https://apps.apple.com/app/id6846646392`. Until launch the site says "Coming in January" with no link. At launch, replace the `status` pill in `home()` and `intent()` in `build.py` with an App Store badge linking there (add `?ppid=` per intent page when custom product pages exist), and update `status`/`status_sub` in `content.py` and the launch line in `llms()`.

## Copy rules

No brand drug names (HWG, Läkemedelslagen), no weight-loss promises or effect claims, no em dashes, no exclamation marks, never "nothing leaves your phone". German and Swedish are checked by an independent reviewer before each deploy.

Contact: pendel@sorkila.com
