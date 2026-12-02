# Personal site

Mark Balakrishnan's weekend build log covers home automation, AI agents, 3D printing, and Python projects. The site uses HTML, CSS, and vanilla JavaScript. No package installation or application build is needed for a local preview.

## Hosting

GitHub Pages builds the site with Jekyll from the `master` branch. The custom domain in `CNAME` is `mark.balakrishnan.sg`. Cloudflare sits in front of GitHub Pages.

GitHub Pages does not read `_headers`. That file records intended HTTP headers, not proof that the live site sends them.

## Repository layout

| Path | Contents |
|---|---|
| `index.html` | Home page and build log |
| `projects/` | Individual project articles |
| Other root HTML files | Redirects that preserve old project URLs |
| `css/` | Shared styles |
| `js/` | Shared JavaScript |
| `img/` | Original images and other artwork |
| `img/opt/` | Images resized for article pages |
| `img/thumbs/` | Build log thumbnails |
| `videos/` | Project videos |
| `sitemap.xml` | Canonical URLs for sitemap readers |
| `robots.txt` | Crawler policy and sitemap location |
| `llms.txt` | Optional project index for AI tools |
| `tests/` | Offline checks using the Python standard library |

Keep existing project URLs and their redirects intact.

## Local preview

Run this command at the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in a browser. Stop the server with Ctrl+C. This preview serves the checkout directly. It does not reproduce the Jekyll build or Cloudflare HTTP headers.

## Offline checks

Run the Python tests from the repository root to check metadata, links, sitemap entries, and other site rules:

```sh
python3 -m unittest discover tests
```

Inspect HTML diagnostics with HTML Tidy:

```sh
for file in *.html projects/*.html; do
    tidy -q -e "$file"
done
```

Use an HTML5-capable version of Tidy if available. The older version on macOS reports errors for valid HTML5 elements such as `<main>` and `<article>`. Review the diagnostics rather than treating Tidy's exit status alone as proof of invalid HTML.
