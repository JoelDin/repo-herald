# Records launch/keycap-gambit/demo.gif with VHS (https://github.com/charmbracelet/vhs).
# Run it from a clone of keycap-gambit, with keycap_autoplay.py copied next to this tape:
#   echo '{"ui_lang": "en"}' > save.json && vhs keycap-gambit.tape
Output raw.gif
Require python3
Set Shell bash
Set FontFamily "JetBrains Mono"
Set FontSize 16
Set Width 1000
Set Height 640
Set Padding 12
Set Framerate 20
Set Theme "Catppuccin Mocha"
Env KG_SAVE "save.json"
Env PYTHONPATH "."
Hide
Type "clear; python3 keycap_autoplay.py --lang en --mute --no-kitty --seed 7 --unlock-all; exit"
Enter
Sleep 9s
Show
Sleep 38s
