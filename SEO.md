# SEO: submitting the site to search engines

1. **Google Search Console** (search.google.com/search-console):
   - Add a *Domain* property for `carlschuyler.com` and verify it with the DNS TXT record it
     gives you. Cloudflare can add the record automatically.
   - Under Sitemaps, submit `https://carlschuyler.com/sitemap.xml`.
   - Under URL Inspection, request indexing for `https://carlschuyler.com/` and `/about.html`.
2. **Bing Webmaster Tools** (bing.com/webmasters): choose "Import from Google Search Console",
   which verifies the site and brings the sitemap across. Bing's index also feeds DuckDuckGo,
   Yahoo and Ecosia. DuckDuckGo has no submission of its own.
3. **Optional: Cloudflare Crawler Hints.** It notifies IndexNow engines (Bing, Yandex and
   others) when pages change. In the Cloudflare dashboard, open the `carlschuyler.com` zone,
   then **Caching → Configuration** (older layouts: "Cache"), and turn on **Crawler Hints**.
   It is free on every plan and applies to the whole site. The catch: a hint is sent only when a
   page is fetched on a cache miss, and Cloudflare doesn't cache HTML by default, so HTML pages
   send none until a Cache Rule caches them. With a small site and a submitted sitemap it adds
   little. See developers.cloudflare.com/cache/advanced-configuration/crawler-hints/.
4. **Links in:** link the site from GitHub, LinkedIn and each public repo. As of 2027-01-01:
   - **README links:** every public repo's README links to carlschuyler.com: polyglit to the
     home page; the others with a "portfolio" badge to their card (`/#<card>`), and those with a
     guest demo with a "Live demo" badge (`/go/<app>`) too. The demo links are disallowed in
     `robots.txt` and redirect to the app, so the portfolio badge is the one that points search
     at the site. The badges reach the public repos with each `publish-snapshot`.
   - **Repo "Website" field** (the About box): empty on all seven public repos. Each repo's
     `.publish` now has `homepage https://carlschuyler.com`, and `publish-snapshot` sets the field
     on every publish. To set it now without publishing:

     ```sh
     for r in brdzai gnfj morsor pnit polyglit rovester trippypix; do
       gh repo edit carlschuyler/$r --homepage https://carlschuyler.com
     done
     ```

   - **The `carlschuyler` org:** done (its website field and profile README link to the site).
   - **The personal profile (`cschuyle`):** its website field is empty. Set it under GitHub →
     Settings → Public profile → URL, or `gh api -X PATCH user -f blog=https://carlschuyler.com`.
   - **LinkedIn:** add the site under Contact info → Website.

   To re-check:

   ```sh
   for r in brdzai gnfj morsor pnit polyglit rovester trippypix; do
     printf "%-10s homepage=%s README=%s\n" $r "$(gh api repos/carlschuyler/$r --jq '.homepage // ""')" \
       "$(gh api repos/carlschuyler/$r/readme --jq .content | base64 -d | grep -c carlschuyler.com)"
   done
   ```

Google and Bing usually take a few days to a couple of weeks to index a new site.
