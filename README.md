# Phrase Recorder for Mac

**Desktop app** — Double-click Phrase Recorder on the Desktop. Choose Excel and the column settings, or paste one column without a header. Check the site address, click Start and choose your languages in Chrome. Return to the app to confirm and label the language pair. Share the website tab with audio when prompted. Approve the first clip after watching it. Show videos opens the batch folder. Stop after clip pauses before the next phrase. The app uses the installed Python and Chrome on this Mac.


Double-click **Start.command** in Finder. Keep the folder together. Requires Google Chrome and Python 3.11 or newer. The first launch downloads Playwright, openpyxl and imageio-ffmpeg into an isolated environment under Library/Application Support/PhraseRecorder. No subscription or API key is needed.

1. Choose an Excel workbook (.xlsx or .xlsm), worksheet, phrase column and first data row. Use row 2 for one header. Use plain text cells. Blank cells are skipped, hidden rows are included and formulas require cached results.
2. Press Return to save in a named batch folder on your Desktop or type n to choose another destination. Enter the website URL. Log in manually in the new Chrome window, select languages and voice, and return to Terminal. Use a stable URL without secret tokens. The selected phrases will be entered on that site.
3. Enter a consistent label for your language pair and voice. For Google Translate use the English interface at https://translate.google.com/ and explicitly select both languages. The recorder targets **Listen to translation**. On other sites, first enter a harmless example manually if needed to reveal Play. Follow the prompts to click the phrase field and then the **output** Play control. Select No to reteach saved controls if the layout changes.
4. Click **Choose website tab**. Choose Chrome Tab, select the phrase site, enable **Also share tab audio** and verify the preview. Keep both tabs open. The recorder leaves macOS output settings alone and uses no microphone. Only the selected tab is shared. The local preview page is served inside the browser by Playwright.
5. Type START in Terminal. Review the first new MP4, close the player and type GO to approve and continue. Any other response leaves the clip unapproved. Keep the Mac awake. Avoid interacting with the site during a batch. Press Control-C in Terminal to stop.

## Recovery

Each run uses a folder identified by workbook contents, sheet, column, first row, URL, site, language label, URL language codes and controls. Reuse the same settings and parent folder to resume. Change the label when changing a voice or language that is invisible in the URL. The app cannot read every site's language settings. Approved files are skipped only when their checksums match. Unapproved files are preserved under a new name. The progress.log file records clip numbers and outcomes. Incomplete conversions may leave local WebM or partial MP4 files. Use a private destination and run only one copy at a time.

## Limits

The recorder waits for encoded data and sound, then watches media end events, Pause returning to its initial state, or three seconds of silence when no media element is active. It adds one second afterward. A long internal pause can end a clip early. Sound must start within 15 seconds and playback must finish within 120 seconds. An error stops the batch for inspection. Export checks video frames and audio level. These checks cannot verify the spoken words or a slow translation. Review samples throughout large runs. Sites may change controls, throttle requests or block automation. Embedded frames, shadow DOM and some custom editors are unsupported.

For an offline test, run test_offline.py with the installed environment's Python. It uses a mock page, generated frames and tones, plus 1,000 simulated progress entries. It does not share a real screen or contact a translation site.

## Guided setup

Open Phrase Recorder from Applications or its Dock icon. Choose Google Translate, ChatGPT, DeepL, Helen, CTT, K2 Translate, Other website or Mac application. Only Google Translate has been tested live. The other website names are editable profiles. Supply the correct URL and sign in yourself. URLs with queries or fragments are not remembered. Choose languages manually. For a chat service, configure translation instructions yourself before starting.

On custom websites, prepare a harmless example so the response and playback buttons are visible. Review detected controls. When asked to teach, click the input and output Play, then identify Send if needed and the response text. Send workflows wait for changed, stable output. Interfaces that append a new conversation bubble, hide controls until hover, or change layouts may require reteaching. Check the first video and stop if the wrong response plays.

Mac application mode is experimental on Apple silicon with macOS 15 or later. Open a single visible window of the intended app. Use a standard editable field and Play button. Grant Accessibility and Screen & System Audio Recording to the item named by macOS if prompted and restart. No microphone is required. The helper targets one window with ScreenCaptureKit. Audio may include other sounds from the same application. Keep it quiet. Native apps needing a separate submission step, protected content, nonstandard controls, multiple visible windows or externally generated audio may not work. Do not move controls or resize during a batch. The recorder checks the input value and audio level, then waits for four seconds of quiet. A long internal pause can cut off speech. Verify the first result. Native live capture has not been tested.

For packaging, activate a dedicated Python 3.14 environment containing the three dependencies from Start.command. Run package.sh with an unused output path on an Apple silicon Mac with Command Line Tools. The resulting app references the installed Python framework.

## Installed workflow regression

Run `python3 -B test_installed.py` on the test Mac with Phrase Recorder installed in Applications and Tk available. The test imports the installed program, uses a temporary home and Desktop, and opens isolated Chrome sessions. It supplies a local page with generated tones, automatically shares only the uniquely named fixture tab, simulates dialog answers and validates the preview file instead of opening a player. It checks workbook input, pasted text, delayed response and playback, declining and accepting review, completed batch resume, and silent failure. No personal workbook, real website or microphone is used.
