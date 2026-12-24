# Pre-launch audit: 79/100

## To do

- [ ] **Website field** (Medium)
  - It is the first link next to the code, visible on every page of the repository.
  - How to fix it: Point it to a demo, the documentation or the package page: gh repo edit JoelDin/keycap-gambit --homepage "https://..."
- [ ] **A published release** (Medium)
  - It shows the project is ready to use, and packagers need a fixed version.
  - How to fix it: Tag and publish one: gh release create v1.0.0 --repo JoelDin/keycap-gambit --generate-notes
- [ ] **Something to try without installing** (Low)
  - A link that opens in one click gets far more people to try it.
  - How to fix it: Publish a demo on GitHub Pages or itch.io and link it as "Try it" near the top.
- [ ] **CONTRIBUTING guide** (Low)
  - Visitors from a launch may want to help that same day.
  - How to fix it: Add CONTRIBUTING.md: how to run it, how to test it, what help you want.
- [ ] **Open "good first issue" issues** (Low)
  - GitHub shows them to people looking for a project to help.
  - How to fix it: Open two or three small, well explained issues with that label: gh issue create --repo JoelDin/keycap-gambit --label "good first issue"
- [ ] **Issue templates** (Low)
  - Better bug reports in the busiest hours.
  - How to fix it: Add a bug report form in .github/ISSUE_TEMPLATE/bug_report.yml asking for version, system and steps.

## Check by hand

- [ ] **Social preview image** (Low)
  - It is the picture shown when someone shares the link. The public API does not tell whether you have one.
  - How to fix it: Check it by hand: Settings, General, Social preview. Upload a 1280 by 640 image.

## Done

- [x] **GIF or screenshot at the top of the README** (High)
- [x] **One-sentence description** (High)
- [x] **One-line install** (High)
- [x] **Open source licence** (High)
- [x] **At least 5 topics** (High)
- [x] **The top image moves** (Medium)
- [x] **Usage section with examples** (Medium)
- [x] **Automated tests** (Medium)
- [x] **Recent activity** (Medium)
