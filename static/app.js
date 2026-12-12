(() => {
  let proofreadingResult = null;
  let uploadedDocument = null;
  let busy = false;
  const $ = (id) => document.getElementById(id);
  const state = { presets: [], traceId: null, developerMode: localStorage.getItem("ff-developer-mode-v2") === "true" };
  const pretty = (value) => JSON.stringify(value ?? {}, null, 2);
  const score = (value) => typeof value === "number" ? value.toFixed(2) : "—";
  const title = (value) => String(value || "None").replaceAll("_", " ");
  const escape = (value) => String(value ?? "").replace(/[&<>'"]/g, char => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", "'":"&#39;", '"':"&quot;" })[char]);

  async function request(url, options) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Request failed");
    return data;
  }

  function setMessage(message, error = false) {
    const el = $("run-message");
    el.textContent = message;
    el.classList.toggle("error", error);
  }

  function currentTask() {
    return state.developerMode ? $("analysis-mode").value : "pipeline";
  }

  function updateDownloadOptions() {
    const requested = $("pdf-output-yes").checked && !!proofreadingResult;
    const isWord = proofreadingResult?.source_format === "docx";
    $("download-proofread").classList.toggle("hidden", !requested || (isWord && !proofreadingResult.pdf_available));
    $("download-docx").classList.toggle("hidden", !requested || !isWord);
  }

  function correctedContent(data) {
    if (data.preview_blocks) {
      return data.preview_blocks.map(block => block.type === "table"
        ? `<div class="preview-table-wrap"><table class="preview-table"><tbody>${block.rows.map(row => `<tr>${row.map(cell => `<td>${escape(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
        : `<p class="corrected-paragraph">${escape(block.text)}</p>`).join("");
    }
    return `<div class="corrected-text">${escape(data.corrected_text)}</div>`;
  }

  function describeEdits(data) {
    // The API uses Unicode character offsets in the original editable prose.
    const chars = Array.from(data.corrected_text || "");
    let shift = 0;
    return data.edits.map((edit, i) => {
      const replacementLength = Array.from(edit.replacement).length;
      const start = edit.start + shift;
      const end = start + replacementLength;
      let prefix = "", suffix = "";
      if (Number.isInteger(start) && chars.slice(start, end).join("") === edit.replacement) {
        const previousEnd = i ? data.edits[i - 1].end + shift : 0;
        const nextStart = data.edits[i + 1]?.start;
        const rightLimit = Number.isInteger(nextStart) ? end + nextStart - edit.end : chars.length;
        prefix = chars.slice(Math.max(previousEnd, start - 36), start).join("").split("\n").pop();
        suffix = chars.slice(end, Math.min(end + 36, rightLimit)).join("").split("\n")[0];
        if (start > 36 && prefix.length === 36) prefix = "…" + prefix.replace(/^\S*\s/, "");
        if (chars.length - end > 36 && suffix.length === 36) suffix = suffix.replace(/\s\S*$/, "") + "…";
      }
      shift += replacementLength - Array.from(edit.original).length;
      return `${i + 1}. Before: ${prefix}${edit.original}${suffix}\n   After: ${prefix}${edit.replacement}${suffix}`;
    }).join("\n\n");
  }

  function invalidateResult() {
    proofreadingResult = null;
    updateDownloadOptions();
    $("result").classList.add("hidden");
    $("empty-state").classList.remove("hidden");
  }

  function setBusy(value, label) {
    busy = value;
    ["run-button", "input-text", "document-file", "upload-pdf", "upload-word", "use-text-only", "preset-select", "analysis-mode", "writing-provider", "normalize-formatting", "pdf-output-no", "pdf-output-yes", "developer-toggle", "inject-fault", "fault-step"].forEach(id => $(id).disabled = value);
    $("run-button").textContent = value ? (label || "Improving…") : (currentTask() === "proofread" ? "Improve writing" : "Run analysis");
  }

  async function loadStatus() {
    try {
      const data = await request("/api/status");
      if (data.writing_gemini && !data.writing_gemini.configured) {
        $("gemini-option").textContent = "Gemini (API key required)";
      }
      $("runtime-status").textContent = data.server_online
        ? `Local model ready · ${data.active_model}`
        : "Local model offline · run: ollama serve";
      $("runtime-status").classList.toggle("offline", !data.server_online);
    } catch (_) {
      $("runtime-status").textContent = "Status unavailable";
      $("runtime-status").classList.add("offline");
    }
  }

  const writingSamples = [
    { title: "Student email", input_text: "Dear Professor,\n\nThis report present our findings. We needs your feedback before Friday. The final report should uses the same terminology throughout.\n\nThank you,\nThe project team" },
    { title: "Research abstract", input_text: "We tested a file storage system on 3 nodes. Each node have a local cache. The results shows that the cache reduces repeated reads. These experiments has a fixed timeout of 250 ms." },
    { title: "Service update", input_text: "Release notes\n\nThe service provides a new dashboard. Users expects their saved views to remain available. The application now supports uploads..\n\nNext steps\nThe team will monitor requests for 48 hours." }
  ];
  const forensicFallbackSamples = [
    { title: "Clinical triage · fault demo", input_text: "PATIENT TRIAGE REPORT\nPatient has a mild tension headache after dehydration. Family history includes cardiac disease. Patient denies chest pressure, palpitations, shortness of breath, fever, and visual changes." },
    { title: "Financial filing · discrepancy", input_text: "Q3 revenue increased 18.4% year over year to $842.5 million. The company reported a GAAP net loss of $42.8 million because of a one-time $68.0 million restructuring charge." },
    { title: "Security incident · privilege escalation", input_text: "CloudTrail recorded benign port-22 scanner noise and a separate AssumeRole event from dev-deployer-role. The role attempted to read a restricted S3 bucket. No confirmed data exfiltration was recorded." }
  ];
  function activePresets() {
    if (currentTask() === "proofread") return writingSamples;
    return state.presets.length ? state.presets : forensicFallbackSamples;
  }
  function renderPresets() {
    $("preset-select").innerHTML = '<option value="">Choose a sample</option>' + activePresets().map((preset, index) =>
      `<option value="${index}">${escape(preset.title)}</option>`).join("");
  }
  async function loadPresets() {
    const data = await request("/api/presets");
    state.presets = data.presets || [];
    if (currentTask() !== "proofread") renderPresets();
  }

  function renderSteps(trace) {
    $("steps").innerHTML = (trace.spans || []).map((span, index) => `
      <article class="step ${span.judge_score != null && span.judge_score < 0.7 ? "step-failed" : ""}">
        <span class="step-number">${index + 1}</span>
        <div><strong>${escape(title(span.step_name))}</strong><small>${escape(span.status || "unknown")} · score ${score(span.judge_score)} · ${Math.round(span.latency_ms || 0)} ms</small></div>
        <pre>${escape(pretty(span.output_data))}</pre>
      </article>`).join("") || "No span telemetry was returned.";
  }

  function renderRecommendations(items) {
    const el = $("recommendations");
    if (!items?.length) return el.classList.add("hidden");
    el.classList.remove("hidden");
    el.innerHTML = `<div class="card-title">Suggested repair</div>${items.map(item =>
      `<p><strong>${title(item.target_step)}</strong> — ${item.rationale || item.prompt_guideline_prefix}</p>`).join("")}`;
  }

  function clientAnswer(data, digest) {
    const healing = data.healing_verification;
    const document = data.final_document;
    if (["verified", "review", "partial"].includes(document?.status)) {
      return { heading: document.title, body: document.notice || "", sections: document.sections || [], verifiedCount: document.verified_claim_count || 0 };
    }
    if (digest.has_failures) {
      const repair = healing?.accepted
        ? ` The verified repair improved the score from ${score(healing.baseline_score)} to ${score(healing.adapted_score)}.`
        : " The proposed repair was not accepted because it did not safely improve the baseline.";
      return { heading: `Suspected root cause at ${title(digest.root_cause_step)}`,
        body: `${digest.verdict_summary || "A semantic failure was detected in the pipeline."}${repair}` };
    }
    return { heading: "Analysis complete", body: "The quality checks did not flag a pipeline failure. Read the source-backed findings and inspect the stages below. The score does not measure incident severity." };
  }

  function renderResult(data) {
    $("download-proofread").classList.add("hidden");
    $("download-docx").classList.add("hidden");
    proofreadingResult = null;
    const trace = data.trace || {};
    const digest = data.forensics || {};
    state.traceId = trace.trace_id;
    $("empty-state").classList.add("hidden");
    $("result").classList.remove("hidden");
    const answer = clientAnswer(data, digest);
    if (data.simulation?.injected_step) {
      const injected = title(data.simulation.injected_step);
      const predicted = title(digest.root_cause_step || data.root_cause?.root_step_name);
      answer.body = `Test fault injected at ${injected}. The diagnosis selected ${predicted}. ${predicted === injected ? "It found the injected stage." : "It did not identify the injected stage correctly."} ${answer.body || ""}`;
    }
    const sections = answer.sections?.map(section => `<section class="document-section"><h3>${escape(section.heading)}</h3><ul>${section.items.map(item => `<li>${escape(item)}</li>`).join("")}</ul></section>`).join("") || "";
    const resultLabel = data.simulation?.injected_step ? "SIMULATED FAILURE REVIEW" : digest.has_failures ? "FORENSIC DIAGNOSIS" : (answer.sections ? "SOURCE-BACKED BRIEF" : "PIPELINE CHECK COMPLETE");
    $("client-answer").innerHTML = `<p class="eyebrow">${resultLabel}</p><h2>${escape(answer.heading)}</h2>${answer.body ? `<p>${escape(answer.body)}</p>` : ""}${sections}${answer.verifiedCount ? `<p class="verification-count">Built from ${answer.verifiedCount} source-supported finding${answer.verifiedCount === 1 ? "" : "s"}.</p>` : ""}`;
    if (data.final_document?.status === "partial") {
      $("client-answer").querySelector(".eyebrow").textContent = "PARTIAL DOCUMENT ANALYSIS";
    }
    if (data.final_document?.status === "review") {
      $("client-answer").querySelector(".eyebrow").textContent = "REVIEW REPORT";
    }
    const note = $("correction-note");
    if (digest.has_failures || data.healing_verification || data.final_document) {
      note.classList.remove("hidden");
      $("correction-text").textContent = trace.pipeline_name?.startsWith("proofreading_")
        ? "This history shows recorded language checks and retained draft text. Scientific correctness was not assessed."
        : data.final_document?.provenance === "original_source"
        ? "The proposed repair did not pass every stage check. The original document is shown above, including its original timestamps. Inspect the failed stages in Developer tools."
        : data.final_document
        ? `This document uses findings matched against the original source.${digest.has_failures ? " Review the diagnostic findings; source matching does not prove that every issue is resolved." : ""}`
        : digest.has_failures
        ? `We detected an issue in the ${title(digest.root_cause_step)} stage and checked whether a safer repair improved the answer. ${data.healing_verification?.accepted ? "The improved result is shown above." : "No unverified repair was shown as a final answer."}`
        : "The answer was checked against the original document before being shown.";
    } else note.classList.add("hidden");
    const verdictTitle = digest.has_failures ? (digest.verdict_title || "Suspected pipeline issue") : "No pipeline issue flagged";
    const verdictSummary = digest.has_failures ? (digest.verdict_summary || "Review the flagged stage and source evidence.") : "The stage scores measure the quality of this run. They do not measure the seriousness of the source document or prove every statement correct.";
    $("verdict").innerHTML = `<p class="eyebrow">${digest.has_failures ? "DIAGNOSIS" : "QUALITY CHECK"}</p><h2>${escape(verdictTitle)}</h2><p>${escape(verdictSummary)}</p>`;
    $("pipeline-score").textContent = score(trace.final_score);
    $("root-cause").textContent = digest.has_failures
      ? title(digest.root_cause_step || data.root_cause?.root_step_name)
      : "No stage flagged";
    $("propagation-score").textContent = digest.has_failures
      ? (digest.affected_steps_count ? score(digest.overall_propagation_score) : "No downstream stage")
      : "Not applicable";
    $("output-json").textContent = pretty(trace.output_data);
    const audits = trace.metadata?.source_audits || {};
    const judges = trace.metadata?.judge_results || {};
    const disputed = (trace.spans || []).flatMap(span => (audits[span.span_id]?.unsupported || [])
      .filter(item => ["attribution_conflict", "status_conflict", "period_conflict", "numeric_conflict", "negation_conflict", "escalation_conflict", "financial_direction_conflict"].some(key => item[key]))
      .map(item => ({ step: span.step_name, claim: item.claim, source: item.source_quote,
        reason: Object.entries({ attribution_conflict: "Wrong person or family attribution", status_conflict: "Outcome conflicts with source", period_conflict: "Comparison period is unsupported", numeric_conflict: "Number is absent from source", negation_conflict: "Negation conflicts with source", escalation_conflict: "Severe claim is absent from source", financial_direction_conflict: "Financial trend contradicts the source" })
          .filter(([key]) => item[key]).map(([, label]) => label).join(", ") })));
    const judgeIssues = (trace.spans || []).flatMap(span => (judges[span.span_id]?.issues || [])
      .map(issue => ({ step: span.step_name, issue })));
    $("failure-evidence-panel").classList.toggle("hidden", !disputed.length && !judgeIssues.length);
    $("failure-evidence-list").innerHTML = disputed.slice(0, 12).map(item =>
      `<div class="document-section"><strong>${escape(title(item.step))} — ${escape(item.reason)}</strong><p>Generated claim: ${escape(item.claim)}</p><p>Closest source passage: ${escape(item.source || "No matching passage")}</p></div>`
    ).join("") + judgeIssues.slice(0, 8).map(item =>
      `<p><strong>${escape(title(item.step))} judge note:</strong> ${escape(item.issue)}</p>`
    ).join("");
    const citations = data.final_document?.citations || [];
    $("evidence-panel").classList.toggle("hidden", citations.length === 0);
    $("evidence-list").innerHTML = citations.slice(0, 15).map(item =>
      `<div class="document-section"><strong>Result</strong><p>${escape(item.claim)}</p><strong>Source</strong><p>${escape(item.source_quote || "No matching source passage")}</p></div>`
    ).join("");
    $("trace-json").textContent = pretty({ trace, failures: data.failures, propagation: data.propagation, chunk_results: data.chunk_results });
    renderSteps(trace);
    renderRecommendations(data.recommendations || digest.recommendations);
    const healing = data.healing_verification;
    const healingEl = $("healing");
    if (healing) {
      healingEl.classList.remove("hidden");
      healingEl.textContent = healing.accepted
        ? `Adapted run accepted: ${score(healing.baseline_score)} → ${score(healing.adapted_score)}`
        : `Adapted run not applied: ${healing.reason || "it did not improve the baseline."}`;
    } else healingEl.classList.add("hidden");
  }

  async function run() {
    if (busy) return;
    const input = $("input-text").value.trim();
    if (!input) return setMessage("Paste a document or choose a sample scenario.", true);
    setBusy(true);
    setMessage("Running pipeline and semantic evaluation…");
    try {
      $("download-proofread").classList.add("hidden");
      $("download-docx").classList.add("hidden");
      proofreadingResult = null;
      if (input.length > 250000) {
        throw new Error("The document limit is 250,000 characters. Split the document into smaller files.");
      }
      if (currentTask() === "proofread") {
        const provider = $("writing-provider").value || "ollama";
        const isWord = uploadedDocument?.file.name.toLowerCase().endsWith(".docx");
        if (isWord && input !== uploadedDocument.text.trim()) {
          throw new Error("The text preview was edited after upload. Re-upload the DOCX to apply corrections to its original formatting, or clear the file selection to proofread the pasted text.");
        }
        setMessage(isWord ? "Proofreading your Word document while preserving its layout. This can take several minutes." : "Proofreading extracted text. The PDF uses a new layout; upload DOCX to preserve figures, tables, and columns.");
        const data = isWord ? await request(`/api/documents/proofread-docx?normalize_formatting=${$("normalize-formatting").checked}&provider=${provider}`, {
          method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: uploadedDocument.file,
        }) : await request("/api/documents/proofread", {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: input, provider }),
        });
        proofreadingResult = data;
        $("empty-state").classList.add("hidden");
        $("result").classList.remove("hidden");
        const reviewNeeded = data.status !== "completed";
        const qualitySummary = data.quality ? `Writing checks passed for ${data.quality.parts_passed} of ${data.quality.parts} ${data.quality.parts === 1 ? "part" : "parts"}.` : "";
        const editsSummary = data.edits.length === 0 ? "No language edits applied." : `${data.edits.length} language ${data.edits.length === 1 ? "edit" : "edits"} applied.`;
        $("client-answer").innerHTML = `<p class="eyebrow">${reviewNeeded ? "REVIEW NEEDED" : "WRITING CHECKS COMPLETE"}</p><h2>${reviewNeeded ? "Your draft needs further review" : "Your corrected result"}</h2><p>${escape(data.notice)}</p><p>${editsSummary} ${escape(qualitySummary)}</p>${reviewNeeded ? `<p class="hint error">See the items below that still need review.</p>` : ""}${isWord ? `<p>${data.formatting_changes.length} paragraphs cleaned using existing template styles. ${data.protected_paragraphs} complex or reference paragraphs retained unchanged.</p><p class="hint">Text and table preview below. Figures, equation layout, and original page formatting are retained in the Word/PDF downloads.</p>` : ""}<div class="document-section">${correctedContent(data)}</div>`;
        updateDownloadOptions();
        $("download-proofread").textContent = isWord ? "Download corrected PDF" : "Download typeset PDF draft";
        $("correction-note").classList.remove("hidden");
        $("correction-note").open = data.edits.length > 0 || reviewNeeded;
        $("correction-text").textContent = describeEdits(data) || "No corrections applied.";
        const skipped = new Set((data.rejected_edits || []).filter(edit => edit.requires_review).map(edit =>
          `Skipped: "${edit.original}" to "${edit.replacement}" (could change meaning).`));
        if (skipped.size) $("correction-text").textContent += "\n\n" + [...skipped].join("\n");
        if (data.remaining_issues?.length) {
          $("correction-text").textContent += "\n\nItems to review:\n" + data.remaining_issues.map(issue =>
            `Part ${issue.part || "?"}: ${issue.original || ""} - ${issue.reason || "Needs review"}`).join("\n");
        }
        const technical = { ...data, docx_base64: data.docx_base64 ? "[Word download artifact omitted from trace display]" : undefined };
        $("trace-json").textContent = pretty(technical);
        $("verdict").textContent = `Traced writing pipeline: ${data.status}. ${qualitySummary}`;
        renderSteps({ spans: (data.chunk_results || []).flatMap(part => part.trace?.spans || []) });
        $("output-json").textContent = pretty({ status: data.status, remaining_issues: data.remaining_issues, rejected_edits: data.rejected_edits });
        $("recommendations").classList.add("hidden");
        $("healing").classList.add("hidden");
        $("pipeline-score").textContent = score(data.trace?.final_score);
        const diagnoses = (data.chunk_results || []).filter(part => part.root_cause);
        $("root-cause").textContent = diagnoses.length ? diagnoses[0].root_cause.root_step_name : "None";
        const propagationScores = (data.chunk_results || []).map(part => part.propagation?.overall_propagation_score).filter(value => typeof value === "number");
        $("propagation-score").textContent = propagationScores.length ? score(propagationScores.reduce((a, b) => a + b, 0) / propagationScores.length) : "—";
        loadTraces();
        if (reviewNeeded) {
          const geminiError = provider === "gemini" && data.errors.find(item => item.error?.includes("Gemini"))?.error;
          setMessage(geminiError || "A draft is available below, but the writing checks need further review. See the remaining issues before using it.", true);
        } else if (!$("pdf-output-yes").checked) {
          setMessage("Your corrected text is ready below. You can enable the PDF option later without running again.");
        } else {
          setMessage(isWord && !data.pdf_available ? "Word file ready. PDF export needs Microsoft Word installed on the server; use Save as PDF in Word." : "Your corrected result is ready. Review it below, then use the download button.");
        }
        return;
      }
      if (currentTask() === "paper") {
        const data = await request("/api/documents/review-paper", {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: input }),
        });
        renderResult(data);
        $("client-answer").querySelector(".eyebrow").textContent = "RESEARCH PAPER PREFLIGHT";
        $("correction-note").classList.add("hidden");
        setMessage("Paper review complete. See the review scope for checks covered.");
        return;
      }
      const longDocument = input.length > 4000;
      if (longDocument) setMessage("Analyzing the full document in parts. Each part runs extraction, evaluation, and repair; this can take several minutes.");
      const data = await request(longDocument ? "/api/pipeline/run-document" : "/api/pipeline/run", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          input_text: input,
          inject_fault: state.developerMode && $("inject-fault").checked,
          fault_step: $("fault-step").value,
          auto_evaluate: true,
          auto_heal: true,
          auto_structure: true,
        }),
      });
      renderResult(data);
      setMessage(data.forensics?.has_failures ? "Forensics complete. The failed step and downstream effect are shown above." : "Pipeline analysis complete.");
      $("inject-fault").checked = false;
      $("fault-step").hidden = true;
      loadTraces();
    } catch (error) {
      setMessage(error.message, true);
    } finally {
      setBusy(false);
    }
  }

  async function loadTrace(id) {
    try {
      const data = await request(`/api/traces/${id}`);
      renderResult(data);
      window.scrollTo({ top: $("result").offsetTop - 24, behavior: "smooth" });
    } catch (error) { setMessage(error.message, true); }
  }

  async function loadTraces() {
    try {
      const traces = await request("/api/traces?limit=12");
      const items = Array.isArray(traces) ? traces : traces.traces || [];
      $("trace-list").innerHTML = items.map(trace => `<button data-trace="${trace.trace_id}">
        <strong>${trace.pipeline_name || "pipeline"}</strong><span>${score(trace.final_score)} · ${trace.trace_id.slice(0, 8)}</span></button>`).join("") || "No saved traces yet.";
      document.querySelectorAll("[data-trace]").forEach(button => button.onclick = () => loadTrace(button.dataset.trace));
    } catch (_) { $("trace-list").textContent = "Trace history is unavailable."; }
  }

  async function benchmark() {
    const button = $("benchmark-button");
    button.disabled = true;
    $("benchmark-result").textContent = "Running benchmark…";
    try {
      const data = await request("/api/benchmark/self-heal", { method: "POST" });
      $("benchmark-result").textContent = data.adaptation_accepted
        ? `Accepted · score gain ${score(data.score_gain)} · ${data.cases_fixed} case(s) fixed`
        : `No patch accepted · ${data.rollback_reason || "no measurable improvement"}`;
    } catch (error) { $("benchmark-result").textContent = error.message; }
    finally { button.disabled = false; }
  }

  function setDeveloperMode(enabled) {
    state.developerMode = enabled;
    renderPresets();
    document.body.classList.toggle("developer-mode", enabled);
    localStorage.setItem("ff-developer-mode-v2", String(enabled));
    $("developer-toggle").textContent = enabled ? "Client view" : "Developer tools";
    updateFormattingOptions();
    setBusy(false);
    setMessage(enabled ? "Developer tools are visible. Choose a pipeline task or inspect the forensic trace." : "Choose a scenario or paste input, then run the pipeline.");
  }

  $("preset-select").addEventListener("change", (event) => {
    if (event.target.value === "") return;
    const preset = activePresets()[Number(event.target.value)];
    if (preset) {
      $("input-text").value = preset.input_text;
      uploadedDocument = null;
      $("document-file").value = "";
      invalidateResult();
      updateFormattingOptions();
      $("inject-fault").checked = false;
      $("fault-step").hidden = true;
    }
  });
  $("run-button").addEventListener("click", run);
  $("download-proofread").addEventListener("click", async () => {
    if (!proofreadingResult) return;
    try {
      $("download-proofread").disabled = true;
      const isWord = proofreadingResult.source_format === "docx";
      const response = await fetch(isWord ? "/api/documents/export-docx-pdf" : "/api/documents/proofread-pdf", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(isWord ? { docx_base64: proofreadingResult.docx_base64 } : { text: proofreadingResult.corrected_text, edits: proofreadingResult.edits.map(({ original, replacement, reason }) => ({ original, replacement, reason })) }),
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "PDF export failed. Please try again.");
      }
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = "proofread-document.pdf";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch (error) { setMessage(error.message, true); }
    finally { $("download-proofread").disabled = false; }
  });
  $("download-docx").addEventListener("click", () => {
    if (!proofreadingResult?.docx_base64) return;
    const bytes = Uint8Array.from(atob(proofreadingResult.docx_base64), char => char.charCodeAt(0));
    const url = URL.createObjectURL(new Blob([bytes], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "corrected-paper.docx";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  });
  function updateFormattingOptions() {
    $("formatting-options").classList.toggle("hidden", currentTask() !== "proofread" || !uploadedDocument?.file.name.toLowerCase().endsWith(".docx"));
    $("output-options").classList.toggle("hidden", currentTask() !== "proofread");
    $("writing-model-options").classList.toggle("hidden", currentTask() !== "proofread");
    $("use-text-only").classList.toggle("hidden", !uploadedDocument);
  }
  $("analysis-mode").addEventListener("change", () => {
    renderPresets();
    updateFormattingOptions();
    setBusy(false);
    invalidateResult();
  });
  $("writing-provider").addEventListener("change", () => {
    $("writing-provider-note").textContent = $("writing-provider").value === "gemini"
      ? "Document text is sent to Google for proofreading."
      : "";
  });
  ["pdf-output-no", "pdf-output-yes"].forEach(id => $(id).addEventListener("change", updateDownloadOptions));
  $("input-text").addEventListener("input", invalidateResult);
  $("use-text-only").addEventListener("click", () => {
    uploadedDocument = null;
    $("document-file").value = "";
    invalidateResult();
    updateFormattingOptions();
    $("file-message").textContent = "Using the text shown above. Any PDF download will use a new layout.";
  });
  $("document-file").addEventListener("change", async event => {
    uploadedDocument = null;
    updateFormattingOptions();
    const file = event.target.files[0];
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) return setMessage("Choose a file smaller than 10 MB.", true);
    invalidateResult();
    setBusy(true, "Reading document…");
    $("file-message").textContent = "Reading document…";
    try {
      const doc = await request(`/api/documents/parse?filename=${encodeURIComponent(file.name)}`, {
        method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
      });
      $("input-text").value = doc.text;
      uploadedDocument = { file, text: doc.text };
      updateFormattingOptions();
      $("file-message").textContent = `${doc.filename} · ${doc.char_count.toLocaleString()} characters. ${doc.warnings.join(" ")}`;
      setMessage("Document loaded. Choose an analysis mode and run.");
    } catch (error) {
      $("file-message").textContent = "File could not be loaded.";
      setMessage(error.message, true);
    } finally { setBusy(false); }
  });
  $("upload-pdf").addEventListener("click", () => {
    $("document-file").accept = ".pdf";
    $("document-file").click();
  });
  $("upload-word").addEventListener("click", () => {
    $("document-file").accept = ".docx";
    $("document-file").click();
  });
  $("benchmark-button").addEventListener("click", benchmark);
  $("developer-toggle").addEventListener("click", () => setDeveloperMode(!state.developerMode));
  $("inject-fault").addEventListener("change", () => { $("fault-step").hidden = !$("inject-fault").checked; });
  $("inject-fault").checked = false;
  $("fault-step").hidden = true;
  setDeveloperMode(state.developerMode);
  Promise.all([loadStatus(), loadPresets(), loadTraces()]).catch(() => {});
})();
