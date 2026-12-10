// Zeroth Review proposal document - Dark Fleet Radar (22AIE312)
// Run: node tools/make_zeroth_docx.js  ->  docs/Zeroth_Review_Proposal.docx
// Style: clean academic (Georgia body, Calibri headings, horizontal-rule tables),
// handout Section 5 structure. Fill-in slots are yellow-highlighted.

const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
  WidthType, BorderStyle, AlignmentType, HeadingLevel, ShadingType,
  PageNumber, Footer,
} = require("docx");

const NAVY = "0B2545", TEAL = "16697A", INK = "1A1A1A", MUTED = "5C6B73";
const BODY_FONT = "Georgia", HEAD_FONT = "Calibri";
const PAGE_W = 9026; // usable DXA width (A4 - 2x1in margins)

// ---------- helpers ----------
const t = (text, opts = {}) =>
  new TextRun({ text, font: BODY_FONT, size: 21, color: INK, ...opts });
const fill = (text) =>
  new TextRun({ text, font: BODY_FONT, size: 21, color: INK, highlight: "yellow" });

const p = (children, opts = {}) =>
  new Paragraph({ children: Array.isArray(children) ? children : [children], spacing: { after: 140, line: 300 }, ...opts });

const h1 = (text) =>
  new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 300, after: 140 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 26, bold: true, color: NAVY })] });
const h2 = (text) =>
  new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 200, after: 100 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 22, bold: true, color: TEAL })] });

const caption = (text) =>
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 220 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 17, italics: true, color: MUTED })] });

function figure(path, wPx, hPx, cap) {
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(path),
        transformation: { width: wPx, height: hPx } })] }),
    caption(cap),
  ];
}

// booktabs-style table: heavy top/bottom rule, light rule under header, no verticals
function btable(headers, rows, widths, opts = {}) {
  const noB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const cell = (content, i, isHeader) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    borders: isHeader ? { top: noB, bottom: { style: BorderStyle.SINGLE, size: 6, color: NAVY }, left: noB, right: noB }
      : { top: noB, bottom: noB, left: noB, right: noB },
    shading: isHeader ? { type: ShadingType.CLEAR, fill: "FFFFFF" } : undefined,
    margins: { top: 60, bottom: 60, left: 40, right: 40 },
    children: (Array.isArray(content) ? content : [content]).map(line =>
      new Paragraph({ spacing: { after: 20, line: 260 },
        children: [new TextRun({ text: line, font: HEAD_FONT, size: 18,
          bold: isHeader || (opts.boldCol === i), color: isHeader ? NAVY : INK })] })),
  });
  return new Table({
    width: { size: PAGE_W, type: WidthType.DXA },
    columnWidths: widths,
    borders: { top: { style: BorderStyle.SINGLE, size: 12, color: NAVY },
      bottom: { style: BorderStyle.SINGLE, size: 12, color: NAVY },
      left: noB, right: noB, insideHorizontal: noB, insideVertical: noB },
    rows: [
      new TableRow({ tableHeader: true, children: headers.map((x, i) => cell(x, i, true)) }),
      ...rows.map(r => new TableRow({ children: r.map((x, i) => cell(x, i, false)) })),
    ],
  });
}

const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });

// ---------- document ----------
const doc = new Document({
  creator: "Dark Fleet Radar team",
  title: "Dark Fleet Radar - Zeroth Review Proposal",
  description: "22AIE312 Big Data Analytics course project proposal",
  styles: { default: { document: { run: { font: BODY_FONT, size: 21, color: INK } } } },
  sections: [{
    properties: {},
    footers: { default: new Footer({ children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "Dark Fleet Radar  ·  Zeroth Review Proposal  ·  page ",
        font: HEAD_FONT, size: 16, color: MUTED }),
        new TextRun({ children: [PageNumber.CURRENT], font: HEAD_FONT, size: 16, color: MUTED })] })] }) },
    children: [
      // ============ cover header ============
      new Paragraph({ spacing: { after: 40 },
        children: [new TextRun({ text: "AMRITA VISHWA VIDYAPEETHAM, COIMBATORE", font: HEAD_FONT, size: 18, color: MUTED, charSpacing: 20 })] }),
      new Paragraph({ spacing: { after: 30 },
        children: [new TextRun({ text: "Big Data Analytics (22AIE312)  ·  Course Project  ·  Zeroth Review, 16 December 2026", font: HEAD_FONT, size: 18, color: MUTED })] }),
      new Paragraph({ spacing: { after: 160 },
        children: [new TextRun({ text: "Dark Fleet Radar", font: HEAD_FONT, size: 44, bold: true, color: NAVY })] }),
      new Paragraph({ spacing: { after: 220 },
        children: [new TextRun({ text: "Global maritime intelligence and dark-ship detection on the public AIS archive", font: HEAD_FONT, size: 24, color: TEAL })] }),

      btable(
        ["Team member", "Roll number", "Module ownership"],
        [
          ["Butthukuri Sanaith Reddy", "[fill: roll no.]", "Ingestion, HDFS + MapReduce, repository"],
          ["[fill: member 2]", "[fill: roll no.]", "Spark SQL + MLlib + evaluation"],
          ["[fill: member 3]", "[fill: roll no.]", "Streaming + MongoDB + demo"],
          ["[fill: member 4 (if any)]", "[fill: roll no.]", "GraphX + benchmarks + report"],
        ],
        [2800, 2200, 4026], { boldCol: 0 }),
      gap(),
      p([t("Repository: "), t("github.com/Sainath-Reddy7/dark-fleet-radar", { font: HEAD_FONT, color: TEAL }),
        t(".  Proposed as a custom topic under Section 4 of the course handout; approval requested from the course instructor before the review.")]),

      // ============ 1. problem statement ============
      h1("1.  Problem Statement"),
      p([t("Every commercial vessel above 300 gross tonnes must broadcast its identity, position, speed and heading through AIS, the Automatic Identification System (SOLAS V/19). These signals are picked up by coastal stations and satellites, and the archives are public. Vessels engaged in sanctions evasion, oil smuggling and illegal fishing exploit a simple weakness in this system: they switch the transponder off. A ship that ") , t("\u201Cgoes dark\u201D", { italics: true }), t(" near a choke point, transfers cargo covertly, and reappears hours later is effectively invisible to ordinary monitoring. The IMO-tracked dark fleet is estimated at over a thousand vessels; in 2026 alone the EU has sanctioned dozens of shadow-fleet tankers and the US introduced the SHADOW Fleet Sanctions Act (S.2904). Finding these events today is largely manual analyst work.")]),
      p([t("We want to answer three specific, testable questions:")]),
      p([t("RQ1.  ", { bold: true }), t("Can distributed trajectory reconstruction detect intentional AIS blackouts (offshore gaps longer than six hours) and loitering rendezvous across archives of a hundred million position reports or more?")], { spacing: { after: 80, line: 300 } }),
      p([t("RQ2.  ", { bold: true }), t("Do MLlib classifiers (bi-class SVM and logistic regression) trained on window-function kinematic features beat simple rule-based baselines on this imbalanced data?")], { spacing: { after: 80, line: 300 } }),
      p([t("RQ3.  ", { bold: true }), t("Can a streaming replay flag a vessel that goes silent within 30 seconds, and does PageRank on the port-to-port voyage graph identify the ports the network depends on most?")], { spacing: { after: 160, line: 300 } }),
      ...figure("docs/assets/problem-map.png", 560, 415,
        "Figure 1. The problem, geographically: our study area with ports from ports.csv, monitored choke points, and an illustrative dark-ship event (synthetic track on real coastlines)."),
      ...figure("docs/assets/cases-diagram.png", 580, 439,
        "Figure 2. The four behaviour cases our pipeline must tell apart: normal traffic (baseline), an AIS blackout, a loitering rendezvous, and a position jump that implies impossible speed."),

      // ============ 2. dataset ============
      h1("2.  Dataset"),
      p([t("We use the historical AIS archive of the Danish Maritime Authority (DMA), which covers the Danish straits and the south-western Baltic - one of the busiest and most politically sensitive shipping regions in the world. The archive sits in a public S3 bucket and needs no account or API key; we verified availability, file layout and schema on 8 December 2026.")]),
      btable(["Item", "Verified value"], [
        ["Source", "Danish Maritime Authority, historical AIS data (aisdata.ais.dk, S3, eu-central-1)"],
        ["Organisation", "daily zips since Mar 2024 (YYYY/aisdk-YYYY-MM-DD.zip, 0.5-0.8 GB each); monthly zips earlier (16-18 GB)"],
        ["Volume", "about 20 M+ position reports per day; archive reaches back to 2006"],
        ["Record format", "26-column CSV: timestamp, MMSI, latitude, longitude, navigational status, SOG, COG, heading, IMO, name, ship type, draught, destination, ..."],
        ["Known quirks", "Danish locale: ';' or ',' delimiters, decimal commas, dd/MM/yyyy HH:mm:ss timestamps; duplicate reports when several base stations hear the same ping"],
        ["Licence and ethics", "Free public vessel telemetry mandated by international law; not personal data; DMA cited in the report; no raw data committed to Git"],
      ], [2200, 6826]),
      gap(),
      h2("2.1  Scale plan"),
      p([t("Following the handout advice to prototype on a sample and then grow, we commit to three scales: " ),
        t("sample", { bold: true }), t(" = one day (about 20 M rows, 0.6 GB zipped) for development in the course Docker cluster; "),
        t("subset", { bold: true }), t(" = one week (about 140 M rows, 4 GB) for the first scale timing; "),
        t("full", { bold: true }), t(" = one month (about 600 M+ rows, 17 GB) on the lab server if hardware allows. Download is automated by scripts/download_ais.py in the repository, with a verified URL builder and resume support.")]),

      // ============ 3. why big data ============
      h1("3.  Why This Problem Needs Big Data Tools"),
      p([t("Volume.  ", { bold: true }), t("A single day is about 20 M rows and roughly 5 GB of CSV; a month crosses 600 M rows. Holding just the five numeric columns of one month in pandas needs more than 60 GB of RAM before any computation starts.")]),
      p([t("Velocity.  ", { bold: true }), t("AIS is a continuous worldwide stream. Dark-ship detection is latency-sensitive in a way batch analytics is not: the alarm is only useful while the event is unfolding, which is why the pipeline has a streaming layer.")]),
      p([t("Variety.  ", { bold: true }), t("Positional CSV, static vessel metadata, a trade graph derived from port calls, and geo-indexed serving documents - four shapes of data in one pipeline.")]),
      p([t("Veracity.  ", { bold: true }), t("The data is genuinely dirty: malformed rows, duplicate base-station reports, decimal commas, and deliberately spoofed positions. Cleaning is a first-class stage, not an afterthought.")]),
      p([t("Skew.  ", { bold: true }), t("A busy ferry emits thousands of pings a day while an anchored vessel emits few. This skew is exactly what makes combiners and custom partitioners necessary rather than cosmetic - a point we can demonstrate and measure.")]),
      p([t("As a baseline we will time a single-node pandas implementation of one aggregate on the one-day sample and report it next to the Spark numbers.")]),

      // ============ 4. pipeline ============
      h1("4.  Planned Pipeline"),
      ...figure("docs/assets/architecture.png", 600, 257,
        "Figure 3. System architecture: a Lambda-style pipeline. The batch layer computes recomputable historical truth; the speed layer fires live alarms; MongoDB serves both."),
      p([t("Ingestion (Unit 1).  ", { bold: true }), t("Daily zips land in HDFS under /darkfleet/raw. A classic Hadoop MapReduce job written in Java validates and normalises the Danish-locale CSV: the mapper parses and drops malformed lines, a combiner collapses duplicate same-second reports from overlapping base stations, a custom partitioner routes every ping of a vessel to one reducer, and a secondary sort hands the reducer each vessel's pings in time order. The output is a canonical clean table (mmsi, epoch, lat, lon, sog) under /darkfleet/clean.")]),
      p([t("RDD layer (Unit 2).  ", { bold: true }), t("The same cleaning job is re-expressed as Spark RDD transformations so the two can be benchmarked against each other. Detector classes (dark gap, loitering, speed anomaly) then run per vessel over grouped pair RDDs. Lineage, fault tolerance and persistence are demonstrated here for the report.")]),
      p([t("Analytics and ML (Unit 3).  ", { bold: true }), t("DataFrames and Spark SQL rebuild per-vessel tracks with lead/lag window functions, detect port calls by geofencing against our ports.csv, and expose a voyage star schema. MLlib then trains the two classifiers named in the syllabus - bi-class linear SVM and logistic regression - on behavioural features, class-weighted for imbalance, with a 70/30 split.")]),
      p([t("Streaming, graph and serving (Unit 4).  ", { bold: true }), t("A replay server re-broadcasts a real day of AIS over a socket at configurable speed-up. Spark Streaming keeps per-vessel state and fires a dark-ship alert when an underway vessel falls silent past its threshold. GraphX builds the port-to-port trade graph from batch port calls and runs PageRank and connected components. MongoDB stores alerts and vessel dossiers with a 2dsphere index for \u201Cwhat happened near this choke point\u201D queries.")]),

      // ============ 5. tools and units ============
      h1("5.  Tools and Course Units Covered"),
      btable(["Unit", "Tools we use", "Where"], [
        ["Unit 1", "HDFS; classic MapReduce (mapper, combiner, custom partitioner, secondary sort); distributed search; Scala functional foundations", "AisCleanJob, AisSearchJob; Ais.scala, ConsList.scala"],
        ["Unit 2", "Spark Core: pair RDDs, groupByKey vs reduceByKey, joins; lineage and task-kill recovery; cache() persistence benchmark", "MrTemplateClean, Detectors"],
        ["Unit 3", "DataFrames and typed Datasets; Spark SQL window functions; star schema; MLlib bi-class SVM + logistic regression", "VoyageSQL, SuspicionModel"],
        ["Unit 4", "Spark Streaming (stateful, checkpointed); GraphX (PageRank, connected components, subgraph); MongoDB (geo queries, aggregation)", "DarkShipAlert, TradeGraph, MongoDossier"],
      ], [1000, 4700, 3326]),
      gap(),
      p([t("Wide transformations are explicitly demonstrated and explained in the report: groupByKey, reduceByKey and the join of tracks with the vessel registry. A topic-by-topic mapping of all syllabus items (54 topics across the four units) is maintained in SYLLABUS_COVERAGE_MAP.md in the repository.")]),

      // ============ 6. evaluation ============
      h1("6.  Evaluation Plan"),
      h2("6.1  Detection quality"),
      p([t("Dark ships are rare (well under five percent of vessels), so raw accuracy is meaningless and we will not report it as a headline. Both classifiers are compared against two baselines - a majority-class baseline and a rule-only detector with no machine learning - on precision, recall, F1 and area under the precision-recall curve, with class weights on the training side. Ground truth comes from two sources: deterministic gap and loitering events that the rules themselves can verify, plus a controlled injection of synthetic dark-gap and position-spoofing trajectories into a copy of the sample.")]),
      h2("6.2  Systems and scalability"),
      p([t("Runtime is measured against input size across the three scales (day, week, month) and reported as a table and a plot. The same cleaning job runs three ways - classic MapReduce, RDD and DataFrame - for a like-for-like comparison. We additionally measure the cache() speed-up on a reused dataset, the shuffle-volume reduction from the combiner, and end-to-end alert latency in the streaming replay (target: under 30 seconds from silence onset). Spark UI and YARN UI screenshots with stage-level explanation go into the report, as the handout requires.")]),

      // ============ 7. work split and schedule ============
      h1("7.  Work Split and Schedule"),
      p([t("Module ownership is fixed now so that every member has visible commits from the first week, as the handout expects. Dates follow the course calendar exactly.")]),
      btable(["Milestone (handout)", "Date", "What will be ready"], [
        ["Zeroth review", "Dec 15-19", "This proposal; repository already scaffolded and pushed (ingestion, detectors, scripts, figures)"],
        ["Data and pipeline check", "Dec 28 - Jan 10", "Day and week data in HDFS; MapReduce clean job run; first aggregate results"],
        ["Mid-review", "Jan 25-30", "Workflow and architecture; literature; preprocessing and detectors complete"],
        ["Final demo, viva, report", "Mar 1-15", "ML comparison, GraphX results, live streaming demo, 10-15 page report"],
      ], [2600, 1500, 4926]),

      // ============ 8. risks ============
      h1("8.  Risks and Backup Plan"),
      btable(["Risk", "Mitigation"], [
        ["Hardware or Docker memory limits (a handout pitfall)", "Prototype on the one-day sample first; raise YARN/Docker limits explicitly; run batch and streaming stages sequentially, never concurrently"],
        ["Scarce ground-truth labels", "Deterministic gap and loitering events plus controlled synthetic anomaly injection give supervised evaluation despite real dark ships being rare"],
        ["Dataset size against disk quota", "Week scale (4 GB) is the committed deliverable; day scale always fits; month is attempted only on the lab server"],
        ["Late integration risk", "A crude end-to-end run already exists in week one (the sbt batch driver over the sample); integration is never left to the end"],
      ], [3400, 5626]),
      gap(),

      // ============ 9. references ============
      h1("9.  References"),
      p([t("[1] Danish Maritime Authority, Historical AIS data, aisdata.ais.dk (public S3 archive), accessed December 2026.")], { spacing: { after: 60 } }),
      p([t("[2] 22AIE312 Big Data Analytics, Course Project Handout, Amrita Vishwa Vidyapeetham, 2026.")], { spacing: { after: 60 } }),
      p([t("[3] Apache Software Foundation, Apache Hadoop and Apache Spark documentation (3.5.x), 2026.")], { spacing: { after: 60 } }),
      p([t("[4] MongoDB Inc., MongoDB documentation: geospatial queries and aggregation pipeline, 2026.")], { spacing: { after: 60 } }),
      p([t("[5] Natural Earth, 1:50m coastline data (map background in Figure 1), public domain.")], { spacing: { after: 60 } }),
      p([t("[6] Press and IMO reporting on dark fleets and the SHADOW Fleet Sanctions Act (S.2904), 2024-2026, cited in the report.")], { spacing: { after: 60 } }),
      gap(),
      p([new TextRun({ text: "Acknowledgement: parts of the proposal drafting and code scaffolding were prepared with AI assistance (ZCode and Gemini) under the course policy on AI tools; all content was reviewed, verified and is understood by the team.", font: HEAD_FONT, size: 17, italics: true, color: MUTED })]),
    ],
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("docs/Zeroth_Review_Proposal.docx", buf);
  console.log("wrote docs/Zeroth_Review_Proposal.docx");
});
