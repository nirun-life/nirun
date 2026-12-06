import {afterEach, beforeEach, describe, expect, test} from "@odoo/hoot";
import {
    DictationController,
    selectionNeighbours,
    spaceAround,
} from "@web_speech_dictation/dictation/dictation_controller.esm";

describe.current.tags("headless");

class MockSpeechRecognition {
    constructor() {
        this.lang = "";
        this.continuous = false;
        this.interimResults = false;
        this.started = false;
        this.aborted = false;
        this.onresult = null;
        this.onerror = null;
        this.onend = null;
        MockSpeechRecognition.instances.push(this);
    }
    start() {
        this.started = true;
    }
    stop() {
        if (this.onend) {
            this.onend();
        }
    }
    abort() {
        this.aborted = true;
    }
}
MockSpeechRecognition.instances = [];

function finalResult(transcript) {
    const result = [{transcript}];
    result.isFinal = true;
    return {resultIndex: 0, results: [result]};
}

function interimResult(transcript) {
    const result = [{transcript}];
    result.isFinal = false;
    return {resultIndex: 0, results: [result]};
}

function makeState() {
    return {
        error: false,
        interimTranscript: "",
        languageError: false,
        languages: [{code: "en_US", recognitionCode: "en-US", name: "English"}],
        listening: false,
        selectedLanguage: "en_US",
        transcript: "",
    };
}

function makeTextarea(value) {
    const textarea = document.createElement("textarea");
    textarea.value = value;
    return textarea;
}

describe("web_speech_dictation", () => {
    let originalRecognition = window.SpeechRecognition;

    beforeEach(() => {
        MockSpeechRecognition.instances = [];
        originalRecognition = window.SpeechRecognition;
        window.SpeechRecognition = MockSpeechRecognition;
    });
    afterEach(() => {
        window.SpeechRecognition = originalRecognition;
    });

    test("buffer accumulates finalized speech across pause/resume cycles", () => {
        const state = makeState();
        const controller = new DictationController({state, getTarget: () => null});

        controller.start();
        const firstSession = MockSpeechRecognition.instances.at(-1);
        firstSession.onresult(interimResult("hel"));
        // Interim speech is shown while listening
        expect(state.interimTranscript).toBe("hel");
        firstSession.onresult(finalResult("hello "));
        expect(state.transcript).toBe("hello ");

        // Pause: ends this recognition session, unfinalized speech is dropped
        controller.stop();
        expect(state.listening).toBe(false);
        expect(state.interimTranscript).toBe("");
        expect(state.transcript).toBe("hello ");

        // Resume: a new underlying recognition instance, the buffer keeps growing
        controller.start();
        const secondSession = MockSpeechRecognition.instances.at(-1);
        expect(secondSession).not.toBe(firstSession);
        secondSession.onresult(finalResult("world"));
        expect(state.transcript).toBe("hello world");
    });

    test("a resumed session is separated from the buffer by a space", () => {
        const state = makeState();
        const controller = new DictationController({state, getTarget: () => null});

        controller.start();
        MockSpeechRecognition.instances.at(-1).onresult(finalResult("this is a test"));
        controller.stop();
        controller.start();
        // The browser starts the first result of a session without a space
        MockSpeechRecognition.instances.at(-1).onresult(finalResult("second part"));
        controller.stop();
        controller.start();
        MockSpeechRecognition.instances.at(-1).onresult(finalResult(" third part"));

        expect(state.transcript).toBe("this is a test second part third part");
    });

    test("spaceAround and selectionNeighbours", () => {
        expect(spaceAround("word", "a", "b")).toBe(" word ");
        expect(spaceAround("word", " ", "")).toBe("word");
        const editable = document.createElement("div");
        editable.innerHTML = "<p>first</p><p>before after</p>";
        document.body.appendChild(editable);
        const text = editable.lastChild.firstChild;
        const selection = window.getSelection();
        const range = document.createRange();
        range.setStart(text, 7);
        selection.removeAllRanges();
        selection.addRange(range);
        // Inside the text
        expect(selectionNeighbours(editable)).toEqual([" ", "a"]);
        range.setStart(text, 0);
        range.collapse(true);
        selection.removeAllRanges();
        selection.addRange(range);
        // Nothing before: the previous paragraph is another block
        expect(selectionNeighbours(editable)).toEqual(["", "b"]);
        editable.remove();
    });

    test("applyToField('cursor') inserts at the snapshotted caret", () => {
        const textarea = makeTextarea("before after");
        const state = makeState();
        state.transcript = "middle ";
        const controller = new DictationController({state, getTarget: () => textarea});
        controller.selectionSnapshot = {type: "textarea", start: 7, end: 7};

        controller.applyToField("cursor");

        expect(textarea.value).toBe("before middle after");
        // The buffer is cleared after applying
        expect(state.transcript).toBe("");
    });

    test("applyToField('cursor') adds a space only where the text would touch", () => {
        const textarea = makeTextarea("beforeafter");
        const state = makeState();
        state.transcript = " middle ";
        const controller = new DictationController({state, getTarget: () => textarea});
        controller.selectionSnapshot = {type: "textarea", start: 6, end: 6};

        controller.applyToField("cursor");

        expect(textarea.value).toBe("before middle after");
        // The caret is after the inserted text
        expect(textarea.selectionStart).toBe("before middle ".length);
    });

    test("applyToField('tail') appends at the end regardless of the snapshot", () => {
        const textarea = makeTextarea("before after");
        const state = makeState();
        state.transcript = " more";
        const controller = new DictationController({state, getTarget: () => textarea});
        controller.selectionSnapshot = {type: "textarea", start: 0, end: 0};

        controller.applyToField("tail");

        expect(textarea.value).toBe("before after more");
    });

    test("applyToField('replace') overwrites the whole field", () => {
        const textarea = makeTextarea("old content");
        const state = makeState();
        state.transcript = "new content";
        const controller = new DictationController({state, getTarget: () => textarea});

        controller.applyToField("replace");

        expect(textarea.value).toBe("new content");
    });

    test("discard clears the buffer without touching the field", () => {
        const textarea = makeTextarea("untouched");
        const state = makeState();
        state.transcript = "would have been inserted";
        const controller = new DictationController({state, getTarget: () => textarea});

        controller.discard();

        expect(textarea.value).toBe("untouched");
        expect(state.transcript).toBe("");
        expect(state.interimTranscript).toBe("");
    });

    test("applyToField writes nothing when the buffer is empty", () => {
        const textarea = makeTextarea("unchanged");
        const state = makeState();
        const controller = new DictationController({state, getTarget: () => textarea});

        controller.applyToField("tail");

        expect(textarea.value).toBe("unchanged");
    });
});
