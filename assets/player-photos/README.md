# Player photo assets

This folder is populated by the Collect reusable player photos GitHub Actions workflow.

- The collector searches Wikimedia Commons.
- It saves only files whose individual metadata identifies an accepted reuse license (CC0, CC BY, CC BY-SA, or public domain).
- Non-commercial and no-derivatives licenses are excluded.
- photo-manifest.json records player ID, name, club, league, source file page, author/credit and license.
- Matches are conservative: the Commons file title must contain the player's original name (or Japanese name if no original name exists).
- Players without a matching reusable photo are left without an image.

Check each file's license and attribution before use. Other rights, including personality rights, may apply independently of copyright:
https://commons.wikimedia.org/wiki/Commons:Reuse
