# Explore the documents

The office is planning visits to Aster Vale Observatory. Six emails, six notes and six PDFs sit in different files. One email forwards another. If you read them together, what is worth asking before you promise anything?

## Try it with no setup

Open the extracted [document exercise](../demo/discovery.html) in a browser. It includes two saved readings by the same local AI and the text it read. You can search and challenge either reading offline. Use fictional details throughout.

1. In **Original files**, compare the first two records. On 18 May, 18 people booked the shuttle. The last one leaves at 21:40. The final viewing ends at 22:05, a 15-minute walk from the stop.
2. Open **The AI left out a possible source**. The AI dismissed the minibus as being on a different date. The diary says 18 May too. Choose **Use this record in my challenge**. You can also find the diary by searching for `22:30` in **Browse all records**.
3. Pick **Narrow the question**. A useful objection might be “Even if the driver signs, one 12-seat trip leaves at least six of the 18 without seats.” For the next check, ask the transport desk which group the minibus serves, whether the driver signed and what covers the remaining guests. Choose **Record my challenge**.
4. Select **With one new note**. Someone promised a school a particular library book. What does the shelf note actually say about which copies can leave? Who made the promise? The AI names a team. Check whether any record establishes that.
5. Switch back. Your objection is still beside the original suggestion. Record a second view if you disagree. **Download review notes** saves a readable text file with both readings, cited text, source identifiers, recorded challenges and any second opinions. Unsubmitted drafts stay out of the file. Anyone with the file can read or edit it. Use **Review new records → Save a handoff** to carry the five original questions, their recorded challenges and later judgments into a fresh offline session. Other model runs and drafts stay in the tab. See the [handoff guide](changes.md).

The two readings used the same instructions. The AI generated the questions. The walkthrough above is a human review written after seeing its answers. An AI can spot a genuine problem and get the explanation wrong. Try checking its arithmetic about the Star Dials, or locating the people and the locked room in the delivery email. A second opinion from the same model can repeat the mistake.

## Ask a new question with the local model

Use the full project, Python 3.10 or later and a local installation of Ollama with `qwen3:4b-instruct-2507-q4_K_M` available. The office ZIP contains just the offline pages and license. The project does not install or download models. Check the installed name with `ollama list`. Start the local service if needed.

In the project folder run the command below. On Windows use `py -3` in place of `python3`.

```sh
python3 start.py --fresh --local-model
```

Open the link printed in the terminal. Choose **Explore the documents**.

- Open **Try your own fictional note**. Add one new detail of up to 800 characters, then choose **Ask the local AI to look again**. Each run starts with the original collection and only that note. A blank note reruns the original files. Earlier readings remain available in the same tab.
- After you record an objection, choose **Ask the local AI to reconsider**. With a record selected, the model gets your objection and just the selected and originally cited records. Without a selection it looks at the question, objection and full collection again. Your recorded view stays intact even if the AI disagrees or the request fails. You decide whether to take another look.
- The workspace sends a request only when you press a model button. Wait for it to finish. Reopen the exercise from the workspace if you refreshed the tab and the live controls disappeared. Stop the workspace with Ctrl+C.

By default the sample reads only the listed fictional files. An optional [incoming folder](changes.md) is kept separate from model requests. It does not search your drive, inbox or workspace conversations. The model receives text through Ollama at `127.0.0.1:11434`. The exercise expects a trusted local installation. Check its own logs and settings separately. Keep confidential material out. The option is unavailable in custom projects. Nothing here updates task status, sends messages or grants approval.

## How to inspect the evidence

The [source list](../corpus/index.json) records file names, dates, titles and fingerprints. There are no expected questions, business rules or answers in it. The [reader](../library.py) checks the files, takes plain email bodies, reads notes and uses the reviewed text alongside each PDF. It normalizes whitespace. It retains all 18 files for inspection. Only the first copy of each matching body goes into the model, giving 17 distinct texts. Similar paraphrases can still count separately.

The [instructions and checks](../discovery.py) ask the model to compare commitments, dates, quantities and constraints across the texts. It can return zero to five questions. Every proposed question must name two to four distinct supplied records. The program rejects missing or invented identifiers. It cannot prove that a citation supports a claim. A missing question tells you nothing about whether the underlying problem has gone away.

The browser also looks for a time or at least two words of six or more letters from the suggestion that occur only in one other text. It offers that uncited file for inspection. This simple text match runs separately from question generation. A match can be accidental.

The [original run](../examples/discovery.json) includes a second reading for each suggestion. The [comparison run](../examples/extra.json) includes the new fictional note. The demo builder checks the document and instruction fingerprints, model identifier, reference lists and the pairing of second readings with their original questions. Repeating a run can change the suggestions.

## Run a different fictional collection

Work in a separate folder. Follow the [example list](../corpus/index.json). Copy a few entries with their corresponding files or make your own. Use a unique identifier such as `d21` for each record and the same name for its file, such as `d21.md`. A plain email needs a matching subject and date. A PDF needs a matching text file created with `pdftotext -raw -enc UTF-8` and both file fingerprints. Use SHA-256 over the actual bytes. Only include short, reviewed fictional examples that fit in one model request.

```sh
python3 discovery.py --verify-pdfs
python3 discovery.py --folder practice --generate --verify-pdfs
```

The first command compares all six bundled PDF transcripts with fresh Poppler output, in document order. Words, numbers and punctuation must match. Spacing around punctuation and page breaks may differ. The file fingerprints still cover the exact bytes. Without `--verify-pdfs`, the reader checks the saved fingerprints only. The second command uses your `practice` folder, performs a fresh model pass and requests one second reading per question. Open `build/discovery.html` and inspect `build/discovery.json`. Running again replaces those outputs. The bundled demo is unchanged.

The browser and package tests use saved readings and simulated model responses. They test the behavior of the exercise. They do not score the model’s reasoning.
