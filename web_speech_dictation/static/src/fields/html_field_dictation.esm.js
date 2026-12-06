import {patch} from "@web/core/utils/patch";
import {_t} from "@web/core/l10n/translation";
import {useService} from "@web/core/utils/hooks";
import {user} from "@web/core/user";
import {HtmlField} from "@html_editor/fields/html_field";
import {onWillUnmount, useState} from "@odoo/owl";
import {
    DictationController,
    selectionNeighbours,
    spaceAround,
} from "../dictation/dictation_controller.esm";
import {DictationModal} from "../dictation/dictation_modal.esm";

patch(HtmlField.prototype, {
    setup() {
        super.setup(...arguments);
        const orm = useService("orm");
        this.dialog = useService("dialog");
        this.dictationState = useState({
            error: false,
            interimTranscript: "",
            languageError: false,
            languages: [],
            listening: false,
            selectedLanguage: "",
            transcript: "",
            editorReady: false,
        });
        this.dictation = new DictationController({
            state: this.dictationState,
            getTarget: () =>
                this.codeViewRef.el || (this.editor && this.editor.editable),
            applyTranscript: (transcript, mode, snapshot) =>
                this.applyDictationTranscript(transcript, mode, snapshot),
        });
        this.dictation.loadLanguages(orm, user.lang);
        onWillUnmount(() => this.dictation.destroy());
    },

    onEditorLoad(editor) {
        super.onEditorLoad(editor);
        // This.editor is a plain instance property, not reactive state: tell the
        // mic button (bound to dictationReady) that the editor is there.
        this.dictationState.editorReady = true;
    },

    /**
     * Writes the transcript through the editor, so that undo and the dirty state
     * work: select where it goes, then insert it as text.
     * @param {String} transcript
     * @param {String} mode "cursor", "tail" or "replace"
     * @param {Object} [snapshot] the selection when the dictation started
     */
    applyDictationTranscript(transcript, mode, snapshot) {
        if (this.state.showCodeView) {
            if (this.codeViewRef.el) {
                this.dictation.writeTextarea(
                    this.codeViewRef.el,
                    transcript,
                    mode,
                    snapshot
                );
            }
            return;
        }
        if (!this.editor) {
            return;
        }
        const editable = this.editor.editable;
        const selection = this.editor.shared.selection;
        const range = snapshot && snapshot.type === "range" && snapshot.range;
        // A range on the editable itself is the fallback for "no caret in the field"
        const atCaret =
            range &&
            range.startContainer !== editable &&
            editable.contains(range.startContainer);
        if (mode === "cursor" && atCaret) {
            selection.setSelection({
                anchorNode: range.startContainer,
                anchorOffset: range.startOffset,
                focusNode: range.endContainer,
                focusOffset: range.endOffset,
            });
        } else if (mode === "replace") {
            selection.setSelection({
                anchorNode: editable,
                anchorOffset: 0,
                focusNode: editable,
                focusOffset: editable.childNodes.length,
            });
        } else {
            // At the end of the last block, as the 17.0 editor did, not in a new one
            let last = editable;
            while (last.lastElementChild && last.lastChild === last.lastElementChild) {
                last = last.lastElementChild;
            }
            selection.setCursorEnd(last);
        }
        const [before, after] =
            mode === "replace"
                ? ["", ""]
                : selectionNeighbours(editable, selection.getEditableSelection());
        this.editor.shared.dom.insert(spaceAround(transcript, before, after));
        this.editor.shared.history.addStep();
    },

    onDictationClick() {
        this.dictation.snapshotSelection();
        this.dictation.syncSelectedLanguage();
        this.dialog.add(DictationModal, {dictation: this.dictation});
    },

    get dictationSupported() {
        return this.dictation.isSupported;
    },

    get dictationReady() {
        return this.state.showCodeView
            ? Boolean(this.codeViewRef.el)
            : this.dictationState.editorReady;
    },

    get dictationTooltip() {
        if (!this.dictationSupported) {
            return _t("Speech dictation is not supported in this browser.");
        }
        if (!this.dictationReady) {
            return _t("The editor is still loading.");
        }
        if (this.dictationState.languageError) {
            return _t("Dictation languages could not be loaded.");
        }
        if (!this.dictationState.languages.length) {
            return _t("No active dictation languages are available.");
        }
        return _t("Dictate");
    },
});
