# Records the terminal demo with VHS: vhs launch/tools/repo-herald.tape
Output demo-cli-raw.gif
Require repo-herald
Set Shell bash
Set FontFamily "JetBrains Mono"
Set FontSize 16
Set Width 1080
Set Height 720
Set Padding 14
Set Framerate 20
Set TypingSpeed 45ms
Set Theme "Catppuccin Mocha"
Hide
Type `export LANG=en_US.UTF-8 TZ=UTC PS1='$ '; clear`
Enter
Show
Type "repo-herald analyze JoelDin/keycap-gambit"
Sleep 500ms
Enter
Wait+Screen@20s /Next: repo-herald/
Hide
ScrollUp 200
Show
Sleep 4s
ScrollDown 20
Sleep 2500ms
ScrollDown 200
Sleep 3500ms
Hide
Type "clear"
Enter
Sleep 300ms
Show
Type "repo-herald kit JoelDin/keycap-gambit --out launch-kit"
Sleep 400ms
Enter
Wait+Screen@20s /Nothing was published/
Sleep 3500ms
Type "ls launch-kit launch-kit/posts"
Enter
Sleep 4s
