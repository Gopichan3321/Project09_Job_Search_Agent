// build_ppt.js - presentation for Project 9: Job Search Assistant Agent (Python + Agentic AI)
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.join(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "key_results.json")));
const IMG = f => path.join(ROOT, "images", f);
const OUT = path.join(ROOT, "presentation", "Job_Search_Agent_Presentation.pptx");
fs.mkdirSync(path.dirname(OUT), { recursive: true });

const THEME = {
  name: "Violet Compass", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1C1530", lt1: "FFFFFF", dk2: "2E1065", lt2: "F3F0FA",
    accent1: "6D28D9", accent2: "0D9488", accent3: "F59E0B", accent4: "857C99", accent5: "DDD6FE", accent6: "DC2626",
    hlink: "1C6FB5", folHlink: "6B4E9B" },
};
const HEAD = "Cambria";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Job Search Assistant Agent"; pres.author = "Data Analytics Portfolio";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Title Dark", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 7.4, h: 1.8, fontSize: 42, bold: true, color: C.background1, fontFace: HEAD, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 7.4, h: 1.2, fontSize: 19, color: C.accent5, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, fontFace: HEAD, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Project 9 · Job Search Assistant · Python + Agentic AI (Claude tool use)", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent4, align: "right" },
});
pres.defineSlideMaster({
  title: "Closing Dark", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.background1, fontFace: HEAD, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});

const chartBase = () => ({
  catAxisLabelColor: "1C1530", valAxisLabelColor: "857C99", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: "1C1530",
  valGridLine: { color: "E7E3F0", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false, showTitle: true,
  titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: "1C1530",
});
function card(slide, x, y, w, h, head, lines, name, size = 15, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill || C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: name + " card" });
  slide.addText([{ text: head, options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
    ...lines.map((t, i) => ({ text: t, options: { bullet: true, fontSize: size, color: C.text1, paraSpaceBefore: 8, breakLine: i < lines.length - 1 } }))],
  { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: h - 0.4, valign: "top", isTextBox: true, objectName: name + " text" });
}
function badge(slide, x, y, label, fill, name, d = 0.55, fs = 15) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: name });
  slide.addText(String(label), { x, y, w: d, h: d, align: "center", valign: "middle", bold: true, fontSize: fs, color: C.background1, margin: 0, isTextBox: true });
}

// 1 title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "Title Dark", sectionTitle: "Introduction" });
s.addText("Job Search Assistant Agent", { placeholder: "title" });
s.addText("Python + Agentic AI  ·  Claude tool use with 8 tools, memory and human approval  ·  Portfolio Project 9", { placeholder: "body" });
[["Reason", 10.35, 1.2, C.accent1], ["Act", 11.55, 3.1, C.accent2], ["Observe", 9.15, 3.1, C.accent3]].forEach(([t, x, y, col], i) => {
  s.addShape(pres.shapes.OVAL, { x, y, w: 1.5, h: 1.5, fill: { color: col }, line: { type: "none" }, objectName: "loop " + t });
  s.addText(t, { x, y, w: 1.5, h: 1.5, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true });
});
s.addText("repeat until done", { x: 9.15, y: 4.9, w: 3.9, h: 0.4, fontSize: 13, italic: true, color: C.accent5, align: "center", margin: 0, isTextBox: true });
s.addNotes("A chatbot talks about job hunting. An agent does it: it decides which tools to call, reads the results and keeps going until the task is done.");

// 2 problem
s = pres.addSlide({ masterName: "Content", sectionTitle: "Introduction" });
s.addText("Job hunting is a multi-step chore, a good fit for an agent", { placeholder: "title" });
const chore = ["Search boards", "Read postings", "Compare with resume", "Check salary", "Write cover letter", "Track applications"];
chore.forEach((t, i) => {
  const x = 0.6 + i * 2.05;
  badge(s, x + 0.65, 1.6, i + 1, C.accent1, "chore " + i, 0.6, 16);
  s.addText(t, { x, y: 2.3, w: 1.9, h: 0.7, fontSize: 14, align: "center", color: C.text1, margin: 0, isTextBox: true });
});
card(s, 0.6, 3.35, 5.9, 3.35, "Chatbot", ["Answers from general knowledge", "Can't see today's postings or your tracker", "You still do every step yourself"], "bot", 15, "FBEFEF");
card(s, 6.8, 3.35, 5.9, 3.35, "Agent", ["Plans the steps and calls real tools", "Works on live data: job DB, your resume, your tracker", "Asks before changing anything", "Shows every step it took (trace)"], "agent", 15, "E6F5F3");
s.addNotes("The key difference: an agent takes actions in a loop, with tools.");

// 3 architecture
pres.addSection({ title: "How it works" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("The agent loop: Claude decides, Python acts", { placeholder: "title" });
const flow = [["User request", "\"Find analyst jobs and save the best\"", C.background2], ["Claude (brain)", "system prompt + profile + tool schemas → picks a tool", C.accent1],
  ["Tool layer", "Python function runs on SQLite / files", C.background2], ["Observation", "result (or error) goes back to Claude", C.background2], ["Answer", "when no more tools are needed", "E6F5F3"]];
flow.forEach(([h, d, f], i) => {
  const x = 0.6 + i * 2.5, dark = f === C.accent1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 2.2, h: 1.75, fill: { color: f }, line: { type: "none" }, rectRadius: 0.1, objectName: "flow " + i });
  s.addText([{ text: h, options: { bold: true, fontSize: 16, color: dark ? C.background1 : C.text2, breakLine: true } }, { text: d, options: { fontSize: 13, color: dark ? C.background1 : C.text1 } }],
    { x: x + 0.12, y: 1.65, w: 1.96, h: 1.65, valign: "middle", margin: 0, isTextBox: true });
  if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.22, y: 2.33, w: 0.25, h: 0.3, fill: { color: C.accent4 }, line: { type: "none" } });
});
s.addShape(pres.shapes.LINE, { x: 4.0, y: 3.55, w: 5.7, h: 0, line: { color: C.accent3, width: 2, dashType: "dash", beginArrowType: "triangle" }, objectName: "loop back" });
s.addText("loop: up to 8 tool calls per request", { x: 4.0, y: 3.6, w: 5.7, h: 0.4, fontSize: 13, italic: true, color: C.accent3, align: "center", margin: 0, isTextBox: true });
card(s, 0.6, 4.3, 3.85, 2.4, "Memory", ["Short-term: conversation, so \"the second one\" works", "Long-term: profile + tracker in SQLite"], "mem", 14);
card(s, 4.75, 4.3, 3.85, 2.4, "Planning", ["Prompted recipe: search → match top results → rank", "Few, well-chosen calls"], "plan", 14);
card(s, 8.9, 4.3, 3.8, 2.4, "Delegation", ["Cover letters by a separate, cheaper writer model", "Only real achievements"], "deleg", 14);
s.addNotes("Explain stop_reason == tool_use and how tool results go back as messages.");

// 4 tools
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("Eight tools: the agent's hands", { placeholder: "title" });
const tools = [["search_jobs", "filters: keywords, city, mode, salary, experience, recency"], ["get_job_details", "full posting by id"], ["match_resume", "score 0-100, matched and missing skills"],
  ["salary_insights", "P25 / median / P75 by role, city, experience"], ["skill_gap_report", "most-demanded skills vs your resume"], ["list_applications", "read the tracker"],
  ["draft_cover_letter", "tailored letter, saved to outputs/"], ["track_application", "WRITES: add or update the tracker, needs approval"]];
tools.forEach(([n, d], i) => {
  const col = i % 2, row = Math.floor(i / 2), x = 0.6 + col * 6.15, y = 1.5 + row * 1.32, w = n === "track_application";
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 1.15, fill: { color: w ? "FEF3C7" : C.background2 }, line: { type: "none" }, rectRadius: 0.1, objectName: "tool " + n });
  s.addText([{ text: n, options: { bold: true, fontSize: 16, color: C.text2, fontFace: "Courier New", breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1 } }],
    { x: x + 0.25, y, w: 5.5, h: 1.15, valign: "middle", margin: 0, isTextBox: true });
});
s.addNotes("Each tool = Python function + JSON schema. The schema's description tells the model when to use it.");

// 5 market
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("The data behind the tools: 320 postings, 8 roles", { placeholder: "title" });
const sm = Object.entries(R.salary_median_by_role).sort((a, b) => a[1] - b[1]);
s.addChart(pres.charts.BAR, [{ name: "Median LPA", labels: sm.map(x => x[0]), values: sm.map(x => x[1]) }], {
  ...chartBase(), x: 0.6, y: 1.5, w: 5.6, h: 5.2, barDir: "bar", chartColors: sm.map(x => x[0] === "Data Analyst" ? "F59E0B" : "6D28D9"),
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 22, title: "Median salary mid-point (LPA)", objectName: "salary chart" });
s.addImage({ path: IMG("02_skill_demand.png"), x: 6.5, y: 1.55, w: 6.2, h: 3.1, objectName: "skills heat", altText: "Heatmap of extra skills requested by role" });
s.addText("Extras that separate candidates: Tableau for analysts, scikit-learn for data scientists, AWS and FastAPI for GenAI engineers. The skill_gap_report tool reads exactly this.",
  { x: 6.5, y: 4.85, w: 6.2, h: 1.2, fontSize: 14, color: C.text1, margin: 0, isTextBox: true });
s.addNotes("Synthetic, fictional postings, but the analysis is real SQL + pandas over the database the agent queries.");

// 6 session
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("One session, five requests, every step traced", { placeholder: "title" });
s.addImage({ path: IMG("03_agent_trace.png"), x: 0.6, y: 1.5, w: 7.4, h: 2.66, objectName: "trace", altText: "Agent trace showing tool calls per request" });
const sess = R.session;
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.3, y: 1.5, w: 4.4, h: 5.2, fill: { color: C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "chat card" });
s.addText([
  { text: "🧑 " + sess[0].user, options: { bold: true, fontSize: 13, color: C.text2, breakLine: true } },
  { text: "🤖 " + sess[0].answer.split("\n").slice(1, 3).join(" ").replace(/\*\*/g, "").slice(0, 170) + "…", options: { fontSize: 12, color: C.text1, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "🧑 " + sess[1].user, options: { bold: true, fontSize: 13, color: C.text2, breakLine: true } },
  { text: "🤖 " + sess[1].answer.replace(/\*\*/g, ""), options: { fontSize: 12, color: C.text1, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "🧑 " + sess[3].user, options: { bold: true, fontSize: 13, color: C.text2, breakLine: true } },
  { text: "⚠ approval requested → approved", options: { fontSize: 12, italic: true, color: C.accent3, breakLine: true } },
  { text: "🤖 " + sess[3].answer.replace(/\*\*/g, ""), options: { fontSize: 12, color: C.text1 } }],
{ x: 8.5, y: 1.65, w: 4.0, h: 4.9, valign: "top", margin: 0, isTextBox: true, objectName: "chat text" });
s.addText("\"The second one\" and \"the first one\" resolve from memory of the last search.", { x: 0.6, y: 4.46, w: 7.4, h: 0.8, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
s.addNotes("Broad requests fan out (search + 7 match calls); narrow ones take a single tool call.");

// 7 guardrails
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Guardrails: an agent that acts must be safe to trust", { placeholder: "title" });
[["Human approval for writes", "track_application pauses for a yes/no; declined means nothing is written (tested)"], ["Step budget", "max 8 tool calls per request; the model is told to answer with what it has"],
 ["Errors become observations", "bad job id or invalid status returns a readable error, so the model can retry instead of crashing"], ["Grounded facts only", "system prompt: never invent job ids, companies or salaries; use tools"],
 ["Schema-validated inputs", "enums for status, role and work mode; typed numbers"], ["Full trace", "every step logged with tool, arguments, success and latency, for debugging and audit"]].forEach(([h, d], i) => {
  const col = i % 2, row = Math.floor(i / 2), x = 0.6 + col * 6.15, y = 1.55 + row * 1.75;
  badge(s, x, y + 0.1, i + 1, i === 0 ? C.accent3 : C.accent1, "g " + i);
  s.addText([{ text: h, options: { bold: true, fontSize: 17, color: C.text2, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1 } }],
    { x: x + 0.75, y, w: 5.2, h: 1.5, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("Human-in-the-loop for any action with side effects is the most important agent safety pattern.");

// 8 evaluation
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Evaluation: 10 task scenarios", { placeholder: "title" });
const sc = R.scenarios;
s.addTable([[{ text: "Task", options: { bold: true, color: "FFFFFF", fill: { color: "2E1065" } } }, { text: "Tools used", options: { bold: true, color: "FFFFFF", fill: { color: "2E1065" } } },
  { text: "Calls", options: { bold: true, color: "FFFFFF", fill: { color: "2E1065" }, align: "center" } }, { text: "Pass", options: { bold: true, color: "FFFFFF", fill: { color: "2E1065" }, align: "center" } }],
  ...sc.map(r => [r.task, r.tools_used, { text: String(r.steps), options: { align: "center" } }, { text: r.success ? "✔" : "✘", options: { align: "center", color: r.success ? "0D9488" : "DC2626", bold: true } }])],
{ x: 0.6, y: 1.5, w: 8.2, colW: [4.3, 2.6, 0.65, 0.65], fontSize: 12, color: "1C1530", border: { type: "solid", pt: 0.5, color: "DDD6FE" }, rowH: 0.42, fontFace: "Calibri" });
card(s, 9.1, 1.5, 3.6, 5.2, "Read this right", [`${Math.round(R.task_success * 100)}% pass in DEMO MODE, where a hand-written planner handles these request types`, "It proves the tools, memory, approval gate and test harness work end to end", "Run with your Claude key to test the real agent, then add open-ended tasks"], "evalnote", 14);
s.addNotes("Agent evaluation = right tools + right facts in the answer. Track steps and latency too.");

// 9 next steps
s = pres.addSlide({ masterName: "Closing Dark", sectionTitle: "Results" });
s.addText("Next steps", { placeholder: "title" });
[["Run on Claude and stress-test", "Open-ended goals: \"Relocate to Pune for 12+ LPA: best options and what to learn first?\""], ["Real job sources", "Swap the SQLite tool for job-board APIs or a scraper, keeping the same tool schema"],
 ["More actions, same approval gate", "Email drafts, calendar reminders for follow-ups: every write needs approval"], ["Multi-agent split", "Researcher (search and match), writer (letters), coach (skills plan) under one orchestrator"]].forEach(([h, d], i) => {
  const x = 0.6 + (i % 2) * 6.15, yy = 1.55 + Math.floor(i / 2) * 2.65;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: yy, w: 5.95, h: 2.4, fill: { color: "4C1D95" }, line: { type: "none" }, rectRadius: 0.12, objectName: "next " + i });
  badge(s, x + 0.3, yy + 0.3, i + 1, C.accent3, "next badge " + i);
  s.addText(h, { x: x + 1.05, y: yy + 0.28, w: 4.6, h: 0.6, fontSize: 19, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
  s.addText(d, { x: x + 0.3, y: yy + 1.0, w: 5.35, h: 1.25, fontSize: 15, color: C.accent5, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("Project 10 combines Gen AI and Agentic AI further.");

// 10 skills
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Agentic AI skills shown in this project", { placeholder: "title" });
[["Tool design", "Python functions + JSON schemas + descriptions"], ["Agent loop", "tool_use / tool_result messages, stop conditions"], ["Memory", "conversation context + SQLite state"],
 ["Safety", "approval gate, step budget, error recovery"], ["Observability", "step traces, latency, token usage"], ["Evaluation", "scenario tests: right tools + right facts"]].forEach(([h, d], i) => {
  const col = i % 3, row = Math.floor(i / 3), x = 0.6 + col * 4.1, yy = 1.8 + row * 2.2;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: yy, w: 3.8, h: 1.8, fill: { color: C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "skill " + i });
  badge(s, x + 0.25, yy + 0.25, i + 1, i % 2 ? C.accent2 : C.accent1, "skill badge " + i);
  s.addText(h, { x: x + 0.95, y: yy + 0.25, w: 2.7, h: 0.55, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  s.addText(d, { x: x + 0.25, y: yy + 0.95, w: 3.3, h: 0.7, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("Map these to AI engineer job descriptions.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
