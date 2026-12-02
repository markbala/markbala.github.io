# Personal site

Mark's weekend build log uses static HTML, CSS and JavaScript.

## Hosting

Cloudflare Pages project `markbala-github-io` serves the domain
`mark.balakrishnan.sg`, recorded in `CNAME`. Cloudflare reads `_headers`
from the deployed static output.

Set the Pages build command to `python3 tools/build_public.py` and the
build output directory to `public`. This configuration still requires
Mark's approval and action in Pages. The script copies only allowed public
files and assets into that directory. Never deploy the repository root,
tests, tools, README, jobs, docs, Python files or local agent records.

## Preview and checks

Run from the repository root:

```sh
python3 tools/build_public.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

Open http://127.0.0.1:8000/. Stop the server with Ctrl+C. This preview
does not reproduce edge headers, clean URL redirects or the custom 404
response status.

Run the offline checks:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 tools/check-links.py
```

The home page is the full chronological log. Project articles and the
filterable archive live in `projects/`. Shared styles and scripts are
in `css/` and `js/`; original images, resized article images, thumbnails,
social cards and video assets live in `img/` and `videos/`.
Keep existing project URLs and root redirect stubs intact.
