# W3C WAI Easy Checks bookmarklets (vendored)

A11y Agent runs these bookmarklets, unchanged, in its own browser during single-page audits,
and puts a screenshot of each result in the report for a person to review.

## Credit

These bookmarklets come from **[Easy Checks – A First Review of Web Accessibility](https://www.w3.org/WAI/test-evaluate/easy-checks/)**,
by the W3C Web Accessibility Initiative (WAI).

- Easy Checks was developed by the W3C [Education and Outreach Working Group (EOWG)](https://www.w3.org/groups/wg/eowg/),
  with lead editors [Shawn Lawton Henry](https://www.w3.org/People/shawn) and [Kevin White](https://www.w3.org/People/kevin).
  Current version: project lead and editor Kevin White (W3C WAI); primary content contributors Andrew Arch (Intopia)
  and Shawn Lawton Henry (W3C WAI); contributors Jasper Jeurens and Michel Hansma (HAN University of Applied Sciences)
  and the EOWG participants.
- **The bookmarklets were adapted by [Kevin White](https://www.w3.org/People/kevin) from creations by
  [Paul Adam](https://pauljadam.com/bookmarklets/), [Hinderling Volkart](https://github.com/hinderlingvolkart/h123/),
  [Ian Lloyd](https://a11y-tools.com/bookmarklets/) and [Jim Thatcher](https://jimthatcher.com/favelets/).**
- The 2023 update of Easy Checks was supported by the [WAI-CooP project](https://www.w3.org/WAI/about/projects/wai-coop/),
  co-funded by the European Commission under the Horizon 2020 program.
- Full acknowledgements: <https://www.w3.org/WAI/test-evaluate/easy-checks/acknowledgements/>

Copyright © World Wide Web Consortium (W3C®). Used under W3C's terms for reusing WAI material, with attribution:
<https://www.w3.org/WAI/about/using-wai-material/>. Code is subject to the
[W3C Software and Document License](https://www.w3.org/copyright/software-license/).

## Source

- Repository: <https://github.com/w3c/wai-website>, folder `pages/test-evaluate/easy-checks/`
  (each page's `bookmarklet:` front-matter field)
- Commit: `1017ec8` (December 3, 2026), copied December 4, 2026

## Files

For each check (`checks.json` lists them with their W3C page):

- `<check>.bookmarklet.txt`: the `javascript:` bookmarklet exactly as W3C publishes it.
- `<check>.js`: the same code, URL-decoded so it can be read and run. Nothing else is changed.

The checks: page title, language of page, headings, image alternative text, color contrast,
visible keyboard focus, skip link, form field labels, required fields.

## Updating

Copy the `bookmarklet:` field from each page in a newer `w3c/wai-website` commit into
`<check>.bookmarklet.txt`, regenerate the `.js` files by URL-decoding them, and update the commit above.
