; GARMENT DEFECT DIAGNOSIS EXPERT - MILESTONES 6 + 7
; Data-driven sewing + fabric diagnosis with CF reasoning.
; CF weights are LITERATURE-INFORMED HEURISTIC SCORES, NOT published probabilities.
; Technical sources support possible causal relationships, NOT the numerical scores.
; Values are provisional pending validation against confirmed garment factory cases.
; CF magnitude rubric (project-defined): 0.15 weak; 0.35 limited;
; 0.55 moderate; 0.70 strong; 0.85 direct/verified inspection.
; Use negative evidence conservatively: absence of observation does not always exclude cause.
; Sources (consult full pages, not just titles):
; S1 Coats: https://www.coats.com/en/info-hub/Solving-Your-Sewing-Problems/
; S2 Coats: https://www.coats.com/en-us/info-hub/eliminating-seam-puckering/
; S3 SCHMETZ: https://www.schmetzneedles.com/pages/sewing-machine-needle-troubleshooting-guide
; S4 AATCC EP9: https://members.aatcc.org/store/ep9/466/
; S5 Knitted fabric defects: https://ebooks.inflibnet.ac.in/hsp08/chapter/knitted-fabric-defects/
; S6 Industry textile technical note: https://resiltextiles.com/wp-content/uploads/simple-file-list/Technical-Tuesday/2019/TT-Barre-in-fabrics.pdf
; S7 SCHMETZ Needle ABC: https://www.schmetz.com/mm/media/web/7_tochtergesellschaften/bilder_18/schmetz/pdfs_4/nadel_abc/nadel_abc_2024/Schmetz_Nadel_ABC_EN.pdf
; S1/S2/S3/S7: sewing; S4: shade; S5/S6: barré.
; Core template names and symbols preserved for Python and backward.py compatibility.
; No RAG / LLM. Run (console-consult skipped-stitches) in CLIPS.

(deftemplate case (slot defect))
(deftemplate stage (slot value))
(deftemplate question-spec (slot defect) (slot id) (slot prompt) (slot priority (type INTEGER)))
(deftemplate followup-spec (slot defect) (slot trigger-id) (slot trigger-value) (slot id) (slot prompt) (slot priority (type INTEGER)))
(deftemplate question (slot id) (slot prompt) (slot priority (type INTEGER)))
(deftemplate question-request (slot id) (slot prompt))
(deftemplate answer (slot id) (slot value))
(deftemplate hypothesis (slot defect) (slot cause) (slot action))
(deftemplate belief (slot defect) (slot cause) (slot cf (type FLOAT)) (slot action))
(deftemplate evidence-rule (slot defect) (slot question) (slot value) (slot cause) (slot weight (type FLOAT)) (slot source))
(deftemplate pending-evidence (slot cause) (slot source) (slot weight (type FLOAT)))
(deftemplate evidence-applied (slot cause) (slot source) (slot weight (type FLOAT)) (slot old-cf (type FLOAT)) (slot new-cf (type FLOAT)))
(deftemplate investigation (slot question) (slot reason))
(deftemplate top-hypothesis (slot cause) (slot cf (type FLOAT)))

(deffunction combine-cf (?a ?b)
 (if (and (>= ?a 0.0) (>= ?b 0.0)) then
   (return (+ ?a (* ?b (- 1.0 ?a)))))
 (if (and (< ?a 0.0) (< ?b 0.0)) then
   (return (+ ?a (* ?b (+ 1.0 ?a)))))
 (bind ?den (- 1.0 (min (abs ?a) (abs ?b))))
 (if (<= ?den 0.0) then (return 0.0))
 (return (/ (+ ?a ?b) ?den))
)

(deffacts knowledge-catalog
 (hypothesis (defect skipped-stitches) (cause needle-damage) (action "Inspect and replace needle with approved specification"))
 (hypothesis (defect skipped-stitches) (cause needle-mismatch) (action "Verify needle type and size against fabric and thread"))
 (hypothesis (defect skipped-stitches) (cause fabric-support-fault) (action "Inspect fabric support and presser foot with technician"))
 (hypothesis (defect skipped-stitches) (cause hook-timing-fault) (action "Request qualified mechanic hook timing inspection"))
 (question-spec (defect skipped-stitches) (id needle-damaged) (prompt "Is the needle bent, blunt or visibly damaged?") (priority 100))
 (question-spec (defect skipped-stitches) (id needle-suitable) (prompt "Is needle type/size correct for this fabric?") (priority 90))
 (question-spec (defect skipped-stitches) (id flagging) (prompt "Does the fabric lift with the needle during stitching?") (priority 80))
 (question-spec (defect skipped-stitches) (id timing-confirmed) (prompt "Has a technician confirmed incorrect hook timing?") (priority 70))
 (followup-spec (defect skipped-stitches) (trigger-id needle-damaged) (trigger-value yes) (id needle-test) (prompt "After approved needle replacement did skipped stitches improve?") (priority 95))
 (evidence-rule (defect skipped-stitches) (question needle-damaged) (value yes) (cause needle-damage) (weight 0.8) (source needle-visual-check))
 (evidence-rule (defect skipped-stitches) (question needle-damaged) (value no) (cause needle-damage) (weight -0.65) (source needle-visual-check))
 (evidence-rule (defect skipped-stitches) (question needle-suitable) (value no) (cause needle-mismatch) (weight 0.75) (source needle-fabric-compatibility))
 (evidence-rule (defect skipped-stitches) (question needle-suitable) (value yes) (cause needle-mismatch) (weight -0.5) (source needle-fabric-compatibility))
 (evidence-rule (defect skipped-stitches) (question flagging) (value yes) (cause fabric-support-fault) (weight 0.65) (source fabric-movement))
 (evidence-rule (defect skipped-stitches) (question flagging) (value no) (cause fabric-support-fault) (weight -0.35) (source fabric-movement))
 (evidence-rule (defect skipped-stitches) (question timing-confirmed) (value yes) (cause hook-timing-fault) (weight 0.85) (source technician-assessment))
 (evidence-rule (defect skipped-stitches) (question timing-confirmed) (value no) (cause hook-timing-fault) (weight -0.65) (source technician-assessment))
 (evidence-rule (defect skipped-stitches) (question needle-test) (value yes) (cause needle-damage) (weight 0.55) (source test-after-needle-change))
 (evidence-rule (defect skipped-stitches) (question needle-test) (value no) (cause needle-damage) (weight -0.30) (source test-after-needle-change))
 (hypothesis (defect seam-puckering) (cause thread-tension-fault) (action "Review tension settings on a controlled sample"))
 (hypothesis (defect seam-puckering) (cause differential-feed) (action "Inspect feed mechanism and presser foot pressure"))
 (hypothesis (defect seam-puckering) (cause fabric-instability) (action "Check dimensional stability and fabric preparation"))
 (question-spec (defect seam-puckering) (id tension-high) (prompt "Is thread tension excessive in the test sample?") (priority 100))
 (question-spec (defect seam-puckering) (id feeding-uneven) (prompt "Is differential or uneven feeding observed?") (priority 90))
 (question-spec (defect seam-puckering) (id fabric-unstable) (prompt "Is the fabric dimensionally unstable?") (priority 80))
 (question-spec (defect seam-puckering) (id pucker-before-sewing) (prompt "Is similar wrinkling present before sewing?") (priority 70))
 (followup-spec (defect seam-puckering) (trigger-id tension-high) (trigger-value yes) (id tension-test) (prompt "Did a controlled tension adjustment reduce puckering?") (priority 95))
 (evidence-rule (defect seam-puckering) (question tension-high) (value yes) (cause thread-tension-fault) (weight 0.65) (source tension-check))
 (evidence-rule (defect seam-puckering) (question tension-high) (value no) (cause thread-tension-fault) (weight -0.4) (source tension-check))
 (evidence-rule (defect seam-puckering) (question feeding-uneven) (value yes) (cause differential-feed) (weight 0.75) (source feeding-inspection))
 (evidence-rule (defect seam-puckering) (question feeding-uneven) (value no) (cause differential-feed) (weight -0.45) (source feeding-inspection))
 (evidence-rule (defect seam-puckering) (question fabric-unstable) (value yes) (cause fabric-instability) (weight 0.7) (source fabric-stability-check))
 (evidence-rule (defect seam-puckering) (question fabric-unstable) (value no) (cause fabric-instability) (weight -0.45) (source fabric-stability-check))
 (evidence-rule (defect seam-puckering) (question pucker-before-sewing) (value yes) (cause fabric-instability) (weight 0.4) (source pre-sewing-observation))
 (evidence-rule (defect seam-puckering) (question pucker-before-sewing) (value no) (cause fabric-instability) (weight -0.15) (source pre-sewing-observation))
 (evidence-rule (defect seam-puckering) (question tension-test) (value yes) (cause thread-tension-fault) (weight 0.6) (source controlled-tension-test))
 (evidence-rule (defect seam-puckering) (question tension-test) (value no) (cause thread-tension-fault) (weight -0.5) (source controlled-tension-test))
 (hypothesis (defect thread-breakage) (cause poor-thread-condition) (action "Inspect thread quality and replace defective cone"))
 (hypothesis (defect thread-breakage) (cause needle-thread-mismatch) (action "Verify compatible needle and thread specifications"))
 (hypothesis (defect thread-breakage) (cause excessive-thread-tension) (action "Check machine tension settings using sample"))
 (hypothesis (defect thread-breakage) (cause rough-thread-path) (action "Inspect guides and needle plate for burrs safely"))
 (question-spec (defect thread-breakage) (id thread-fraying) (prompt "Is the sewing thread fraying or visibly damaged?") (priority 100))
 (question-spec (defect thread-breakage) (id needle-eye-small) (prompt "Is needle eye too small for the selected thread?") (priority 90))
 (question-spec (defect thread-breakage) (id tension-high) (prompt "Is thread tension excessive?") (priority 80))
 (question-spec (defect thread-breakage) (id thread-path-damaged) (prompt "Are there rough edges along the thread path?") (priority 70))
 (evidence-rule (defect thread-breakage) (question thread-fraying) (value yes) (cause poor-thread-condition) (weight 0.7) (source thread-condition-check))
 (evidence-rule (defect thread-breakage) (question thread-fraying) (value no) (cause poor-thread-condition) (weight -0.3) (source thread-condition-check))
 (evidence-rule (defect thread-breakage) (question needle-eye-small) (value yes) (cause needle-thread-mismatch) (weight 0.8) (source needle-eye-check))
 (evidence-rule (defect thread-breakage) (question needle-eye-small) (value no) (cause needle-thread-mismatch) (weight -0.45) (source needle-eye-check))
 (evidence-rule (defect thread-breakage) (question tension-high) (value yes) (cause excessive-thread-tension) (weight 0.7) (source thread-tension-check))
 (evidence-rule (defect thread-breakage) (question tension-high) (value no) (cause excessive-thread-tension) (weight -0.5) (source thread-tension-check))
 (evidence-rule (defect thread-breakage) (question thread-path-damaged) (value yes) (cause rough-thread-path) (weight 0.85) (source thread-path-inspection))
 (evidence-rule (defect thread-breakage) (question thread-path-damaged) (value no) (cause rough-thread-path) (weight -0.6) (source thread-path-inspection))
 ; Shade rules: AATCC EP9 concerns controlled visual comparison.
 ; Mixed lots/rolls are risk indicators; verified shade difference is stronger.
 (hypothesis (defect shade-variation) (cause shade-lot-mixing) (action "Segregate lots and verify roll to panel traceability"))
 (hypothesis (defect shade-variation) (cause inspection-lighting) (action "Repeat comparison using approved lighting standard"))
 (hypothesis (defect shade-variation) (cause within-roll-variation) (action "Hold affected roll and inspect shade banding"))
 (question-spec (defect shade-variation) (id mixed-lots) (prompt "Were different dye lots or shade bands mixed?") (priority 100))
 (question-spec (defect shade-variation) (id different-rolls) (prompt "Are panels cut from different fabric rolls?") (priority 90))
 (question-spec (defect shade-variation) (id light-standard) (prompt "Was the comparison done under approved lighting?") (priority 80))
 (question-spec (defect shade-variation) (id within-roll) (prompt "Is shade variation visible within one roll?") (priority 70))
 (followup-spec (defect shade-variation) (trigger-id mixed-lots) (trigger-value yes) (id shade-confirmed) (prompt "After standard-lighting comparison, is a visible difference confirmed between the mixed lots?") (priority 95))
 (evidence-rule (defect shade-variation) (question mixed-lots) (value yes) (cause shade-lot-mixing) (weight 0.35) (source lot-trace))
 (evidence-rule (defect shade-variation) (question mixed-lots) (value no) (cause shade-lot-mixing) (weight -0.30) (source lot-trace))
 (evidence-rule (defect shade-variation) (question different-rolls) (value yes) (cause shade-lot-mixing) (weight 0.15) (source roll-trace))
 (evidence-rule (defect shade-variation) (question different-rolls) (value no) (cause shade-lot-mixing) (weight -0.10) (source roll-trace))
 (evidence-rule (defect shade-variation) (question light-standard) (value no) (cause inspection-lighting) (weight 0.8) (source lighting-check))
 (evidence-rule (defect shade-variation) (question light-standard) (value yes) (cause inspection-lighting) (weight -0.5) (source lighting-check))
 (evidence-rule (defect shade-variation) (question within-roll) (value yes) (cause within-roll-variation) (weight 0.85) (source roll-shade-check))
 (evidence-rule (defect shade-variation) (question within-roll) (value no) (cause within-roll-variation) (weight -0.55) (source roll-shade-check))
 (evidence-rule (defect shade-variation) (question shade-confirmed) (value yes) (cause shade-lot-mixing) (weight 0.75) (source controlled-shade-comparison))
 (evidence-rule (defect shade-variation) (question shade-confirmed) (value no) (cause shade-lot-mixing) (weight -0.75) (source controlled-shade-comparison))
 (hypothesis (defect fabric-holes) (cause preexisting-fabric-damage) (action "Quarantine roll and check incoming inspection evidence"))
 (hypothesis (defect fabric-holes) (cause needle-related-fabric-damage) (action "Inspect needle suitability and test garment sample"))
 (hypothesis (defect fabric-holes) (cause contact-surface-damage) (action "Inspect work surfaces safely for sharp edges"))
 (hypothesis (defect fabric-holes) (cause fabric-yarn-weakness) (action "Inspect material and escalate to fabric supplier"))
 (question-spec (defect fabric-holes) (id hole-before-sewing) (prompt "Was the hole observed before sewing?") (priority 100))
 (question-spec (defect fabric-holes) (id hole-at-needle) (prompt "Is the damage concentrated at the stitch line?") (priority 90))
 (question-spec (defect fabric-holes) (id sharp-surface) (prompt "Are sharp edges or burrs found on contact surfaces?") (priority 80))
 (question-spec (defect fabric-holes) (id yarn-weak) (prompt "Is local yarn weakness or breakage observed?") (priority 70))
 (evidence-rule (defect fabric-holes) (question hole-before-sewing) (value yes) (cause preexisting-fabric-damage) (weight 0.85) (source incoming-inspection))
 (evidence-rule (defect fabric-holes) (question hole-before-sewing) (value no) (cause preexisting-fabric-damage) (weight -0.25) (source incoming-inspection))
 (evidence-rule (defect fabric-holes) (question hole-at-needle) (value yes) (cause needle-related-fabric-damage) (weight 0.7) (source stitch-line-inspection))
 (evidence-rule (defect fabric-holes) (question hole-at-needle) (value no) (cause needle-related-fabric-damage) (weight -0.35) (source stitch-line-inspection))
 (evidence-rule (defect fabric-holes) (question sharp-surface) (value yes) (cause contact-surface-damage) (weight 0.85) (source surface-burr-check))
 (evidence-rule (defect fabric-holes) (question sharp-surface) (value no) (cause contact-surface-damage) (weight -0.5) (source surface-burr-check))
 (evidence-rule (defect fabric-holes) (question yarn-weak) (value yes) (cause fabric-yarn-weakness) (weight 0.8) (source yarn-integrity-check))
 (evidence-rule (defect fabric-holes) (question yarn-weak) (value no) (cause fabric-yarn-weakness) (weight -0.45) (source yarn-integrity-check))
 ; Barre rules: yarn and knitting variation can become visible after dyeing.
 ; A negative pre-cut observation is weak contradictory evidence.
 (hypothesis (defect barre-effect) (cause fabric-origin-banding) (action "Inspect fabric before cutting and document repeat pattern"))
 (hypothesis (defect barre-effect) (cause material-lot-variation) (action "Trace yarn and fabric lots and isolate affected rolls"))
 (hypothesis (defect barre-effect) (cause finishing-related-appearance) (action "Compare pre and post finishing samples"))
 (question-spec (defect barre-effect) (id bands-before-sewing) (prompt "Are horizontal bands visible before cutting?") (priority 100))
 (question-spec (defect barre-effect) (id yarn-lot-mixed) (prompt "Were different yarn or fabric lots mixed?") (priority 90))
 (question-spec (defect barre-effect) (id bands-repeat) (prompt "Does the banding repeat regularly across the roll?") (priority 80))
 (question-spec (defect barre-effect) (id washing-changes) (prompt "Did the banding change following washing or finishing?") (priority 70))
 (evidence-rule (defect barre-effect) (question bands-before-sewing) (value yes) (cause fabric-origin-banding) (weight 0.8) (source pre-cut-inspection))
 (evidence-rule (defect barre-effect) (question bands-before-sewing) (value no) (cause fabric-origin-banding) (weight -0.10) (source pre-cut-inspection))
 (evidence-rule (defect barre-effect) (question yarn-lot-mixed) (value yes) (cause material-lot-variation) (weight 0.50) (source lot-trace))
 (evidence-rule (defect barre-effect) (question yarn-lot-mixed) (value no) (cause material-lot-variation) (weight -0.4) (source lot-trace))
 (evidence-rule (defect barre-effect) (question bands-repeat) (value yes) (cause fabric-origin-banding) (weight 0.35) (source band-pattern))
 (evidence-rule (defect barre-effect) (question bands-repeat) (value no) (cause fabric-origin-banding) (weight -0.10) (source band-pattern))
 (evidence-rule (defect barre-effect) (question washing-changes) (value yes) (cause finishing-related-appearance) (weight 0.65) (source post-finish-observation))
 (evidence-rule (defect barre-effect) (question washing-changes) (value no) (cause finishing-related-appearance) (weight -0.35) (source post-finish-observation))
)

; ---------- GENERIC INFERENCE ENGINE ----------

(defrule initialize-hypothesis
 (declare (salience 70))
 (case (defect ?d))
 (hypothesis (defect ?d) (cause ?c) (action ?a))
 (not (belief (cause ?c)))
 =>
 (assert (belief (defect ?d) (cause ?c) (cf 0.0) (action ?a)))
)

(defrule initialize-question
 (declare (salience 60))
 (case (defect ?d))
 (question-spec (defect ?d) (id ?id) (prompt ?text) (priority ?p))
 (not (question (id ?id)))
 (not (answer (id ?id)))
 (not (question-request (id ?id)))
 =>
 (assert (question (id ?id) (prompt ?text) (priority ?p)))
)

(defrule create-follow-up
 (declare (salience 55))
 (case (defect ?d))
 (followup-spec (defect ?d) (trigger-id ?trigger) (trigger-value ?v)
                (id ?id) (prompt ?text) (priority ?p))
 (answer (id ?trigger) (value ?v))
 (not (question (id ?id)))
 (not (answer (id ?id)))
 (not (question-request (id ?id)))
 =>
 (assert (question (id ?id) (prompt ?text) (priority ?p)))
)

; Each matched evidence-rule records its source ID, signed heuristic weight.
(defrule generate-evidence
 (declare (salience 40))
 (case (defect ?d))
 (answer (id ?q) (value ?v&~unknown))
 (evidence-rule (defect ?d) (question ?q) (value ?v)
                (cause ?c) (weight ?w) (source ?s))
 =>
 (assert (pending-evidence (cause ?c) (source ?s) (weight ?w)))
)

(defrule mark-missing
 (declare (salience 35))
 (answer (id ?q) (value unknown))
 (not (investigation (question ?q)))
 =>
 (assert (investigation (question ?q) (reason inspect-or-verify)))
)

(defrule apply-evidence
 (declare (salience 30))
 ?e <- (pending-evidence (cause ?c) (source ?s) (weight ?w))
 ?b <- (belief (cause ?c) (cf ?old))
 =>
 (bind ?new (combine-cf ?old ?w))
 (modify ?b (cf ?new))
 (retract ?e)
 (assert (evidence-applied (cause ?c) (source ?s)
            (weight ?w) (old-cf ?old) (new-cf ?new)))
 (printout t "CF: " ?c " [" ?s "] " ?old " + " ?w " => " ?new crlf)
)

; For frontends: run engine until it emits question-request.
; Python should read request, assert (answer (id ...) (value ...)),
; retract question-request, then run again.
(defrule select-next-question
 (declare (salience 0))
 (case (defect ?d))
 (not (question-request))
 ?q <- (question (id ?id) (prompt ?text) (priority ?p))
 (not (question (priority ?higher&:(> ?higher ?p))))
 =>
 (retract ?q)
 (assert (question-request (id ?id) (prompt ?text)))
)

(defrule finish-consultation
 (declare (salience -30))
 (case (defect ?d))
 (not (question))
 (not (question-request))
 (not (stage (value completed)))
 =>
 (assert (stage (value completed)))
)

(defrule select-top-hypothesis
 (declare (salience -50))
 (case (defect ?d))
 (stage (value completed))
 (not (pending-evidence))
 (belief (defect ?d) (cause ?c) (cf ?v&:(> ?v 0.0)))
 (not (belief (defect ?d) (cf ?higher&:(> ?higher ?v))))
 (not (top-hypothesis (cause ?c)))
 =>
 (assert (top-hypothesis (cause ?c) (cf ?v)))
)

(defrule print-report
 (declare (salience -100))
 (case (defect ?d))
 (stage (value completed))
 (not (pending-evidence))
 (not (report-printed))
 =>
 (printout t crlf "========== GARMENT EXPERT REPORT ==========" crlf
           "Defect: " ?d crlf)
 (do-for-all-facts ((?b belief)) (eq ?b:defect ?d)
   (printout t "Cause: " ?b:cause
             " | CF: " ?b:cf crlf
             "Action: " ?b:action crlf))
 (printout t "Unresolved observations:" crlf)
 (do-for-all-facts ((?x investigation)) TRUE
   (printout t " - " ?x:question " (verification needed)" crlf))
 (printout t "Leading supported hypotheses:" crlf)
 (do-for-all-facts ((?x top-hypothesis)) TRUE
   (printout t " - " ?x:cause " [" ?x:cf "]" crlf))
 (printout t "CFs are heuristic evidence measures, NOT probabilities." crlf)
 (assert (report-printed))
)

; ---------- CONSOLE DEMO ----------
; Valid defect symbols:
; skipped-stitches seam-puckering thread-breakage
; shade-variation fabric-holes barre-effect

(deffunction console-consult (?defect)
 (reset)
 (assert (case (defect ?defect)))
 (bind ?finished FALSE)
 (while (not ?finished) do
   (run)
   (bind ?requests (find-all-facts ((?r question-request)) TRUE))
   (if (> (length$ ?requests) 0) then
     (bind ?r (nth$ 1 ?requests))
     (printout t crlf (fact-slot-value ?r prompt) " (yes/no/unknown): ")
     (bind ?value (read))
     (while (not (member$ ?value (create$ yes no unknown))) do
       (printout t "Answer yes/no/unknown: ")
       (bind ?value (read)))
     (assert (answer (id (fact-slot-value ?r id)) (value ?value)))
     (retract ?r)
    else
     (bind ?finished TRUE)))
 (return TRUE)
)
