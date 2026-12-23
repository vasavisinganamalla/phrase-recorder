# Phrase Recorder for Mac

Record a website reading a list of phrases aloud. Phrase Recorder fills the input, waits for a new result, starts recording and clicks the output speaker. It saves one numbered MP4 per phrase and copies the displayed output into Excel. You choose the site, languages and voice. The app does not translate or correct the text itself.

## Use a tab already open in Chrome (local update)

The default **Current Chrome tab** mode does not launch or redirect Chrome. Choose the normal Chrome profile you want and open your site there. Sign in and set languages yourself.

**One-time setup per profile** — Click Extension setup in the Mac app. In your chosen Chrome profile open chrome://extensions, enable Developer mode and click Load unpacked. Select the extension folder shown in Finder. You can drag the folder from Finder into the folder selection dialog. Pin Phrase Recorder from Chrome’s Extensions menu. No remote debugging is required. If your organization disables unpacked extensions, ask its administrator.

The extension uses activeTab, tabCapture, scripting, an offscreen recorder and a loopback connection to the Mac app. It has no general browser-history, cookie or all-sites permission. Only invoke it on the intended tab. Close private content on that tab before starting.

**Manual recording** — Leave the phrase list empty or click Clear. Click Start recording, then click the pinned extension on your chosen tab, enter the eight-digit code and click Connect this tab. Wait for the Mac app to say Recording, play what you want and click Stop recording in the Mac app. Show results opens the Desktop folder. The manual limit is ten minutes or 512 MB per transfer. Stop earlier for complex video.

**Automatic batch** — Load Excel or paste phrases first. Use DeepL Translator text mode or Google Translate text mode with its English interface and select both languages before connecting. The app fills phrases, clicks the translated speaker, saves separate MP4s and records visible text. Do not change tabs, languages or page content during the batch. Stop after clip ends at a boundary. The extension uses four seconds of quiet after speech and stops on missing output, lost media or timeout. Manual mode is available on other ordinary web tabs. Protected pages and internal Chrome pages may block capture.

**DeepL Excel mode on macOS 15+** — In regular Chrome, select both languages explicitly and keep the translator visible in its own window. Close or pause other Chrome audio first. The Chrome extension provides tab video. A local ScreenCaptureKit helper captures application audio for the marked Chrome window. Other Chrome sounds can be included. It never requests a microphone. Allow Screen & System Audio Recording if macOS prompts. The tab title temporarily changes during each capture. Switching tabs or losing access stops the batch. Reload the unpacked extension after an app update. Manual mode still uses tab audio only and may omit system speech.

The instructions below about Open Chrome apply only to the optional Managed Chrome mode.

## Build on another Mac

Use an Apple silicon Mac running macOS 15 or later, Google Chrome in Applications, and the [Python 3.14 universal installer](https://www.python.org/downloads/macos/) with Tk. Install Apple Command Line Tools with `xcode-select --install` if needed. Wait for installation to finish. The build uses Git, Clang, Swift and the macOS SDK. Internet access is needed for downloads and your target website.

Run these commands in Terminal from a folder where you want the project.

```bash
git clone https://github.com/vasavisinganamalla/phrase-recorder.git
cd phrase-recorder
python3.14 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
./package.sh "$PWD/Phrase Recorder.app"
"./Phrase Recorder.app/Contents/MacOS/PhraseRecorder" --smoke-test
open "Phrase Recorder.app"
```

The smoke test opens a window briefly and prints **GUI ready**. Alternatively, double-click **Start.command** in a fresh checkout to install dependencies, build and open the app. Both methods refuse to replace an existing bundle. For a rebuild, choose another destination such as `./package.sh "$PWD/New Build.app"`.

Quit the test copy. In Finder, drag **Phrase Recorder.app** to Applications, open it there and drag its icon to the Dock. Use the Dock for future launches. The app bundles the Python packages, Playwright driver and FFmpeg. It uses the installed Chrome and the Python interpreter path recorded at build time. Keep Python installed and rebuild on each Mac. This is a local build without Developer ID notarization. Follow your organization's software policy.

## Prepare phrases

Close the workbook in Excel before starting. Use a simple local .xlsx file with one phrase per row in any language. A header is optional. Common headers such as **Phrases**, **Input phrases** and **Source text** are recognized. Leave the next column empty for output. For example, a single column can contain the header Input phrases followed by Good morning and Where is the station? on separate rows.

Visible sheets are scanned. Blank cells are skipped, repeated phrases retain separate rows and hidden rows may be included. If several lists match, choose by worksheet name and sample text. Check the preview and count. Avoid formulas, macros, merged cells, charts and complex formatting. Excel libraries may change advanced features when saving. Keep an independent copy of important workbooks.

## Record a website

1. Click **Choose Excel** and select the file. Alternatively, click **Clear** and paste one phrase per line without a header.
2. Under **Target**, choose **Managed Chrome**, a site and **Open Chrome**. Google Translate opens directly. For another site, navigate there in the new Chrome window. This isolated session cannot attach to your ordinary Chrome tabs. Sign in there if necessary, select your languages and voice, then return to the recorder. Choose the tab by title and domain.
3. Leave **Review first clip before continuing** unchecked for an unattended batch after setup. Enable it for a new site or voice. Click **Start recording**. If requested, enter a consistent language and voice label for resume.
4. Confirm detected controls. For an unfamiliar site, prepare a harmless example so all controls are visible. Follow the prompts to identify the phrase field, translated output speaker, optional Send or Translate button and the text area containing the complete result. Select the output speaker even when a source speaker is also present.
5. On the sharing page, click **Choose website tab**. Under **Chrome Tab**, select that same website and enable **Also share tab audio**. Confirm the preview, then return to Phrase Recorder and approve starting. Chrome may ask for screen recording permission. If macOS prompts, allow the requested app under **System Settings → Privacy & Security → Screen & System Audio Recording** and restart if required. No microphone, virtual audio driver or system output change is required.
6. If review is enabled, watch the first new MP4 and check its language, picture and ending. Close the player and choose **Yes** to continue. Declining keeps it unapproved for retry. Keep the Mac awake and avoid changing the page during recording.
7. Click **Show results** to open the Desktop batch folder. Use **Stop after clip** for a planned pause.

## Files, privacy and recovery

- Each MP4 contains the shared tab and its audio. Each phrase goes to the website you chose. The recorder does not upload videos or workbooks. Desktop files may sync through your own Mac settings.
- For a supported workbook the app backs up the original in **Original workbook** before its first write. It adds the visible output immediately beside the input on the same row. It also keeps a **Translations** workbook in the batch folder. Pasting creates an input and output workbook. No video links or filenames are added to cells.
- A detected lock, changed source, occupied neighboring column or unsupported file may cause a separate copy or a stop. Check the status. Keep the workbook closed during the run. Do not edit the source or results concurrently. A backup and file comparison reduce risk but cannot prevent every race with another writer.
- Reopen the same input with the same target, languages, voice label and controls. Keep the batch folder, backup, hidden metadata and local Application Support settings intact. Approved files with matching checksums are skipped. Missing, changed or rejected clips are retried. The app preserves unverified files separately. Changing inputs or settings can create a new batch.
- Output text, backups, local progress and control profiles may be sensitive. Keep them out of Git. The browser session is temporary.

## Troubleshooting and limits

**No tab appears.** Use Open Chrome in the recorder, then navigate to a secure website in that window. Select its title. If sharing is rejected, choose the exact same tab and include audio. Private browsing can hide the tab identifier.

**No output or sound.** Verify the output text area, speaker, languages and sign-in. The recorder stops if sound does not start within 15 seconds or playback exceeds 120 seconds. It uses media events, button state or three seconds of quiet, then waits an additional second. Long pauses can end clips early. Audio checks cannot verify every word.

**Wrong result or site change.** Stop and teach the controls again. Streaming responses, hidden buttons, embedded frames, protected media and changing page layouts may not work. Google Translate was tested with an English interface. ChatGPT, DeepL, Helen, CTT and K2 Translate are setup options without live compatibility guarantees.

**Mac app mode.** Experimental. Open one visible target window and select **Mac app** and the application. Choose languages there. Follow the prompts for standard editable fields, Play and accessible output text. Allow Accessibility and Screen & System Audio Recording only when prompted. Keep the window layout fixed. Other audio from that app can be included. Apps requiring a separate submit step may be unsupported.

## Local tests

Activate the build environment and run each script from the checkout.

```bash
python3 -B test_inputs.py
python3 -B test_results.py
python3 -B test_writeback.py
python3 -B test_detection.py
python3 -B test_offline.py
python3 -B test_installed.py
```

The final test expects the app in Applications. It opens a dedicated Chrome window with a local fixture, uses a temporary workbook and Desktop, injects isolated synthetic audio, and simulates approval dialogs. It checks review, batch completion, resume, pasted phrases and silent failure. It does not validate live third-party services.

### Care to Translate

Open [Try the app](https://www.caretotranslate.com/learn/try-the-app) in regular Chrome. If verification fails, report it to CTT. Once the demo player is visible, use Current Chrome tab with an empty list. Connect, wait for Recording, play a preset phrase, then stop. For experimental Excel mode load your workbook before connecting. Requires readable language labels, a custom translation field or a unique verbatim match in a rendered phrase list, and a translated speaker. Cross-origin embedded players cannot be inspected. Tested on fixtures only.

### Helen (Worldish)

Open Helen Translate in your regular Chrome profile. Choose Caregiver and Patient languages and start with both text areas empty. In Current Chrome tab mode select Excel, start recording and connect the extension on Helen. Keep the tab visible. Recording starts before typing. The recorder clicks Translate and waits for Patient speech and a fresh result. If the layout changes, playback is silent or a field cannot reset, the batch stops.
