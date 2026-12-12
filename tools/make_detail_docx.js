// Zeroth Review - DETAILED technical explanation document - Dark Fleet Radar
// Companion to the short proposal: the "explain everything to mam" document.
// Run: node tools/make_detail_docx.js  ->  docs/Zeroth_Review_Detailed_Explanation.docx

const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
  WidthType, BorderStyle, AlignmentType, HeadingLevel, ShadingType,
  PageNumber, Footer,
} = require("docx");

const NAVY = "0B2545", TEAL = "16697A", INK = "1A1A1A", MUTED = "5C6B73";
const RED = "D62828";
const BODY_FONT = "Georgia", HEAD_FONT = "Calibri", MONO = "Consolas";
const PAGE_W = 9026;

const t = (text, opts = {}) =>
  new TextRun({ text, font: BODY_FONT, size: 21, color: INK, ...opts });

const p = (children, opts = {}) =>
  new Paragraph({ children: Array.isArray(children) ? children : [children],
    spacing: { after: 140, line: 300 }, ...opts });

const h1 = (text) =>
  new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 150 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 27, bold: true, color: NAVY })] });
const h2 = (text) =>
  new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 220, after: 110 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 22, bold: true, color: TEAL })] });

const caption = (text) =>
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 220 },
    children: [new TextRun({ text, font: HEAD_FONT, size: 17, italics: true, color: MUTED })] });

const mono = (lines, cap) => [
  new Paragraph({ spacing: { before: 100, after: 40 }, shading: { type: ShadingType.CLEAR, fill: "F4F6F7" },
    children: lines.map((l, i) => new TextRun({ text: l, font: MONO, size: 17, color: INK, ...(i > 0 ? { break: 1 } : {}) })) }),
  cap ? caption(cap) : new Paragraph({ spacing: { after: 120 }, children: [] }),
];

function figure(path, wPx, hPx, cap, type = "png") {
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 },
      children: [new ImageRun({ type, data: fs.readFileSync(path),
        transformation: { width: wPx, height: hPx } })] }),
    caption(cap),
  ];
}

function btable(headers, rows, widths, opts = {}) {
  const noB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const cell = (content, i, isHeader) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    borders: isHeader
      ? { top: noB, bottom: { style: BorderStyle.SINGLE, size: 6, color: NAVY }, left: noB, right: noB }
      : { top: noB, bottom: noB, left: noB, right: noB },
    margins: { top: 50, bottom: 50, left: 40, right: 40 },
    children: (Array.isArray(content) ? content : [content]).map(line =>
      new Paragraph({ spacing: { after: 10, line: 250 },
        children: [new TextRun({ text: line,
          font: opts.mono && !isHeader ? MONO : HEAD_FONT,
          size: opts.mono && !isHeader ? 16 : 18,
          bold: isHeader || (opts.boldCol === i),
          color: isHeader ? NAVY : INK })] })),
  });
  return new Table({
    width: { size: PAGE_W, type: WidthType.DXA }, columnWidths: widths,
    borders: { top: { style: BorderStyle.SINGLE, size: 12, color: NAVY },
      bottom: { style: BorderStyle.SINGLE, size: 12, color: NAVY },
      left: noB, right: noB, insideHorizontal: noB, insideVertical: noB },
    rows: [new TableRow({ tableHeader: true, children: headers.map((x, i) => cell(x, i, true)) }),
      ...rows.map(r => new TableRow({ children: r.map((x, i) => cell(x, i, false)) }))],
  });
}

const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });

// ============================ document ============================
const doc = new Document({
  creator: "Dark Fleet Radar team",
  title: "Dark Fleet Radar - Detailed Technical Explanation (Zeroth Review)",
  styles: { default: { document: { run: { font: BODY_FONT, size: 21, color: INK } } } },
  sections: [{
    footers: { default: new Footer({ children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "Dark Fleet Radar  ·  Detailed Explanation  ·  page ",
        font: HEAD_FONT, size: 16, color: MUTED }),
        new TextRun({ children: [PageNumber.CURRENT], font: HEAD_FONT, size: 16, color: MUTED })] })] }) },
    children: [

      // ================= cover =================
      new Paragraph({ spacing: { after: 40 },
        children: [new TextRun({ text: "AMRITA VISHWA VIDYAPEETHAM, COIMBATORE", font: HEAD_FONT, size: 18, color: MUTED, charSpacing: 20 })] }),
      new Paragraph({ spacing: { after: 30 },
        children: [new TextRun({ text: "Big Data Analytics (22AIE312)  ·  Zeroth Review companion document  ·  December 2026", font: HEAD_FONT, size: 18, color: MUTED })] }),
      new Paragraph({ spacing: { after: 120 },
        children: [new TextRun({ text: "Dark Fleet Radar - the full explanation", font: HEAD_FONT, size: 38, bold: true, color: NAVY })] }),
      p([t("This document accompanies our one-page proposal. It explains the problem from first principles, exactly how each anomaly is detected, what our dataset physically looks like, how every stage of the pipeline uses it, what already exists in the world on this problem, and one extension we are adding after verifying it this week: a "), t("live feed of real ships", { bold: true }), t(" alongside the historical archive.")]),

      // ================= 1. the problem =================
      h1("1.  The problem, explained from zero"),
      h2("1.1  What ships broadcast, and who hears it"),
      p([t("AIS, the Automatic Identification System, is a radio protocol that the IMO requires from essentially all commercial vessels (SOLAS Chapter V, Regulation 19). Every few seconds - faster when a ship moves fast - a vessel broadcasts a short digital message on the VHF marine band: who I am (a 9-digit MMSI number), where I am (latitude and longitude from GPS), how I am moving (speed over ground, course, rate of turn, heading), and what I am (ship type, dimensions, draught, destination). Coastal stations and satellites pick these messages up. The result is a planetary, public, continuously updated record of almost every significant ship on Earth.")]),
      p([t("Our dataset is exactly this record for the Danish straits and the south-western Baltic - kept by the Danish Maritime Authority and published free of charge as daily CSV archives.")]),
      h2("1.2  Going dark"),
      p([t("A transponder can be switched off. When a vessel carrying sanctioned crude oil wants to transfer cargo at sea without being seen, when a trawler enters a protected fishery, or when a smuggler crosses a border at night, the cheapest evasion technology in the world is the AIS off-switch. The ship simply vanishes from every public screen and reappears hours later, sometimes hundreds of kilometres away, claiming it never moved.")]),
      p([t("This is not a marginal problem. A "), t("Nature", { italics: true }), t(" paper in 2024 fused two petabytes of satellite imagery with more than fifty billion AIS positions and concluded that roughly "), t("three quarters of industrial vessels at sea are not publicly tracked", { bold: true }), t(", and that up to 30% of transport and energy vessels in some regions were not broadcasting at all. The IMO-tracked dark fleet is estimated at over a thousand vessels; during 2026 the EU sanctioned dozens of shadow-fleet tankers and the US Senate saw the SHADOW Fleet Sanctions Act (S.2904). Detecting these events is today largely manual analyst work at commercial intelligence firms - which is precisely the gap a big-data pipeline can attack.")]),
      h2("1.3  Why the Danish straits"),
      p([t("We chose the DMA archive for three practical reasons. First, it is genuinely free - no account, no API key, no rate limit - which respects the course rule against credentialed datasets. Second, the region is dense: the passage between the North Sea and the Baltic funnels a large share of European shipping through a handful of narrow choke points (Skagen, the Kattegat, the Bornholm gap), and choke points are where going dark is most meaningful. Third, the data is dirty in useful ways - Danish decimal commas, mixed delimiters, duplicate reports - which gives our Unit 1 cleaning stage a real job rather than a cosmetic one.")]),
      ...figure("docs/assets/problem-map.png", 560, 415,
        "Figure 1. Our study area: real coastlines, the ports we geofence (ports.csv), monitored choke points, and an illustrative dark-ship event."),

      // ================= 2. the cases & detection =================
      h1("2.  The four behaviour cases, and exactly how we find them"),
      p([t("Everything our pipeline does reduces to telling four behaviour patterns apart in time-ordered position reports. Figure 2 shows them side by side; the subsections below give the detection logic and a worked numeric example for each, exactly as implemented in our Scala detector classes.")]),
      ...figure("docs/assets/cases-diagram.png", 580, 439,
        "Figure 2. The four cases as the pipeline sees them. Dots are received AIS position reports."),
      ...figure("docs/assets/cases-diagram.gif", 520, 390,
        "Figure 2b. The same four cases, animated (best viewed in Word 365 or PowerPoint): healthy cruise, AIS blackout with the red ripple, rendezvous loiter, impossible jump.", "gif"),
      h2("2.1  Case 1 - normal traffic (the baseline)"),
      p([t("A healthy vessel pings every 2 to 30 seconds depending on speed, her position advances consistently with her reported speed, and she moves between ports on sensible routes. No detector fires. This case matters scientifically: everything we call an anomaly is defined by its distance from this baseline, and the rule-only detector "), t("is", { italics: true }), t(" the formal description of it.")]),
      h2("2.2  Case 2 - the dark gap (DarkGapDetector)"),
      p([t("Logic.  ", { bold: true }), t("Sort a vessel's pings by time. For every consecutive pair, compute the gap in hours. If the gap exceeds 6 hours AND the vessel was moving before the silence (speed over ground above 2 knots - a parked ship going quiet is normal, a moving one is not), raise an alert whose metric is the gap length in hours. The severity score is gap-hours capped at a 48-hour maximum.")]),
      ...mono([
        "last ping : 01/06/2025 02:10  position (54.95, 14.35)  SOG 11.2 kn   <- underway",
        "next ping : 01/06/2025 16:20  position (55.75, 16.05)  SOG  9.8 kn",
        "gap       : 14.17 h > 6 h   AND   SOG_before 11.2 > 2 kn",
        "=> ALERT  DARK_GAP  metric = 14.17  severity = 14.17/48 = 0.30",
        "distance between the two pings: 96 km - she moved, silently.",
      ], "A worked dark-gap example with real field names from our dataset."),
      p([t("Why it is harder than it looks:  ", { bold: true }), t("fishing vessels legitimately go quiet while working, and satellites do not hear every corner of every ocean. Our 2-knot underway filter and the 6-hour threshold remove most of this noise, and the classifier on top learns the remainder from context (where, how often, what ship type).")]),
      h2("2.3  Case 3 - loitering (LoiteringDetector)"),
      p([t("Logic.  ", { bold: true }), t("A rendezvous - for example a covert ship-to-ship transfer - shows up as a vessel that stays inside a small circle (radius 1 km) for a long time (more than 120 minutes) in open water, far from any port. We detect it by walking the time-ordered track and measuring how long the vessel remains within the radius of her own earlier position.")]),
      p([t("Worked example:  ", { bold: true }), t("MT BALTICA enters a slow circle at (15.6, 55.8); for the next 3 hours 40 minutes every ping lands within 0.8 km of the first one - 220 pings inside one tiny circle. Alert, metric 220 minutes, and the unregistered partner vessel holding station 3 nautical miles away is the detail an analyst would circle in red.")]),
      h2("2.4  Case 4 - the impossible jump (SpeedAnomalyDetector)"),
      p([t("Logic.  ", { bold: true }), t("Spoofing means broadcasting a false position. The cheapest tell is arithmetic: take two consecutive pings, divide the great-circle distance between them by the time difference, and you get the speed the ship "), t("must", { italics: true }), t(" have moved at. If that implied speed wildly exceeds the speed the ship herself reported, one of the two numbers is a lie.")]),
      ...mono([
        "ping A : 01/06/2025 04:00  (54.50, 12.20)  reported SOG  2.0 kn (drifting)",
        "ping B : 01/06/2025 04:30  (55.10, 12.90)",
        "great-circle distance 68 km in 0.5 h  =>  implied speed 28 kn",
        "delta = 28 - 2 = 26 kn > 8 kn threshold  =>  ALERT SPEED_ANOMALY",
      ], "The arithmetic of a spoofing hint."),
      h2("2.5  From alerts to a suspicion score (the ML layer)"),
      p([t("The three detectors are deterministic and explainable - they give us labels. The MLlib layer then asks a subtler question: given a vessel's full behavioural profile (gap count and hours, loitering minutes, speed variance, night-time activity fraction, implied-speed violations), is this vessel suspicious - LogisticRegression and the bi-class linear SVM named in our syllabus, trained class-weighted, compared against two baselines (majority-class and rule-only) on precision, recall, F1 and PR-AUC, never raw accuracy, because dark ships are under five percent of vessels.")]),
      ...figure("docs/assets/problem-map.gif", 460, 345,
        "Figure 3. The animated problem map (best viewed in Word 365 or PowerPoint - the tanker sails, goes dark at the red ripple, reappears and loiters).", "gif"),

      // ================= 3. the dataset =================
      h1("3.  Our dataset - what it physically looks like"),
      h2("3.1  One row, field by field"),
      p([t("Each position report is one CSV row with 26 fields, published in the publisher's Danish locale - semicolons or commas as separators, decimal commas in numbers, and day-first timestamps. A realistic row (spaces added for readability):")]),
      ...mono([
        "Timestamp            01/06/2025 02:10:44      <- when the base station heard it",
        "Type of mobile       Class A                   <- the vessel class that matters",
        "MMSI                 219006141                 <- the vessel's 9-digit identity",
        "Latitude             54,3122                   <- decimal comma, not a typo",
        "Longitude            12,8901",
        "Navigational status  Under way using engine",
        "SOG / COG / Heading  12,4 / 87,3 / 86",
        "Ship type            Container ship",
        "Draught / Destination  6,4 / DKCPH",
        "(+ 16 more: ROT, IMO, callsign, name, cargo, dimensions, ETA, source...)",
      ]),
      p([t("The full 26-column schema is published by the DMA inside the bucket; our parser (src/main/scala/dk/darkfleet/Ais.scala) reads it field by field and our Java MapReduce job reads the same columns in Hadoop.")]),
      h2("3.2  Size, in honest numbers"),
      btable(["Scale", "Raw size", "Rows", "Role"], [
        ["1 day (sample)", "0.5-0.6 GB zipped, ~5 GB CSV", "~20 million", "development in the Docker cluster"],
        ["1 week (subset)", "~4 GB zipped", "~140 million", "first scale-timing evidence"],
        ["1 month (full)", "~17 GB zipped", "~600 million+", "lab-server run if hardware allows"],
      ], [1900, 2800, 2000, 2326]),
      gap(),
      p([t("For perspective: one day of one small sea is twenty million rows. The archive reaches back to 2006. This is why the handout's first listed pitfall - a dataset that fits comfortably in laptop memory - is not our problem.")]),
      h2("3.3  The dirty-data catalogue, and what we do about each"),
      btable(["Quirk", "Why it happens", "Our handling"], [
        ["Decimal commas (57,8794)", "Danish locale of the publisher", "replace ',' with '.' at parse time"],
        ["';' or ',' between fields", "format varied across archive years", "delimiter auto-sniffing per file/line"],
        ["dd/MM/yyyy HH:mm:ss timestamps", "day-first Danish dates", "explicit format in every parser"],
        ["Duplicate pings", "several base stations hear the same transmission", "combiner + reducer dedup on (mmsi, second)"],
        ["Malformed rows / junk in MMSI", "radio noise, sensor faults", "validation in the mapper; counted, dropped"],
        ["Missing SOG/draught/destination", "Class-B and partial messages", "empty-field handling; NaN-safe detectors"],
      ], [2600, 3200, 3226]),
      gap(),
      h2("3.4  Where it lives and how it arrives"),
      p([t("scripts/download_ais.py pulls chosen days straight from the public S3 bucket (verified links in the README) with resume support; scripts/put_to_hdfs.sh loads them into HDFS under /darkfleet/raw and prints the fsck block report we must show in the final report. Raw data never enters Git - the handout forbids it and our .gitignore enforces it.")]),

      // ================= 4. how we use it =================
      h1("4.  How the pipeline uses the dataset - one ping's journey"),
      p([t("The clearest way to explain the system is to follow a single position report from the raw file to the dossier.")]),
      btable(["Stage", "Input -> Output", "What happens to our ping"], [
        ["1. HDFS (U1)", "daily zip -> blocks on /darkfleet/raw", "it lands in a 128 MB block, replicated"],
        ["2. MapReduce clean (U1)", "raw CSV -> /darkfleet/clean", "mapper parses it (comma fixed), combiner kills its twin from a second base station, partitioner sends it to the reducer holding its vessel, secondary sort seats it in time order"],
        ["3. RDD detectors (U2)", "clean rows -> alerts", "it joins its vessel's track; if it is the ping before 14 hours of silence, it becomes the DARK_GAP alert's anchor"],
        ["4. SQL + ML (U3)", "tracks -> features -> score", "window functions give it gap/implied-speed columns; its vessel's profile reaches the SVM and logistic models"],
        ["5. GraphX (U4)", "port calls -> trade graph", "its voyage becomes one edge; PageRank counts it toward its ports' importance"],
        ["6. Streaming twin (U4)", "live/replayed pings -> alarm", "the same logic runs in 10-second micro-batches; last-seen state per vessel; silence past threshold fires the live alert"],
        ["7. MongoDB (U4)", "alerts -> dossiers", "the alert becomes a BSON document with GeoJSON coordinates, queryable by $near any choke point"],
      ], [1750, 2300, 4976]),
      gap(),
      ...figure("docs/assets/architecture.png", 600, 257,
        "Figure 4. The same journey, drawn: batch truth on top, live alarms in the middle, serving below."),
      p([t("The same cleaning job deliberately exists twice - once as classic Java MapReduce, once as Spark RDD transformations - so the report can benchmark the two and explain, with numbers, why the industry moved from one to the other.")]),

      // ================= 5. existing work =================
      h1("5.  What already exists (and where we fit)"),
      h2("5.1  Academic state of the art"),
      p([t("Paolo et al., 2024, ", { }), t("Nature", { italics: true }), t(" - \u201CSatellite mapping reveals extensive industrial activity at sea\u201D. Two petabytes of satellite imagery plus 50+ billion AIS positions and deep learning produced the first global map of industrial activity at sea; the headline finding is that ~75% of industrial vessels are not publicly tracked. This is the strongest published evidence that the dark-fleet problem is real and large - and the paper's data-fusion scale is big data in the purest sense.")]),
      p([t("Kroodsma et al., 2022, ", { }), t("Scientific Reports", { italics: true }), t(" - fused AIS with satellite radar (SAR) to estimate the size of non-broadcasting longline fleets; the methodology of cross-checking AIS gaps against imagery is exactly the pattern our gap detector automates at course scale.")]),
      p([t("Welch et al., 2024, ", { }), t("One Earth", { italics: true }), t(" - AI-based global monitoring of fishing vessels, including behaviour classification from track features, the same family of features our MLlib layer uses.")]),
      p([t("NOAA / Global Fishing Watch maintain public AIS-gap analyses (their map marks fishing vessels silent for 24 h or more) and detect dark fleets at night by cross-referencing VIIRS satellite lights against AIS - reported finding that deliberate AIS disabling obscures about 6% of fishing-vessel activity.")]),
      h2("5.2  Commercial systems"),
      p([t("Windward, Spire Maritime, Lloyd's List Intelligence and TankerTrackers sell exactly this capability to governments and insurers: maritime-domain awareness from AIS plus satellite data, with dark-ship detection as a headline feature. Their stacks are closed and their data partly proprietary; a university team cannot rent a SAR satellite constellation.")]),
      h2("5.3  Our honest position"),
      p([t("We are not competing with Nature papers or commercial platforms. Our contribution is educational and reproducible: an end-to-end open pipeline - public data, open-source stack, every stage mapping to a syllabus unit - that demonstrates the core methodology (gap, loitering and implied-speed detection; behavioural classification; graph context) on a real, dirty, genuinely large archive, with benchmarks a laptop can reproduce. In viva terms: the ideas are proven in the literature; the engineering is ours.")]),

      // ================= 6. live feed =================
      h1("6.  New this week: a live feed of real ships (verified)"),
      p([t("Until now our streaming demo replayed a historical day. We have verified a genuinely live option: "), t("aisstream.io", { bold: true }), t(", a free WebSocket API that broadcasts real-time AIS messages from a global terrestrial network. One free API key, one WebSocket connection (wss://streams.aisstream.io), and a subscription message with a bounding box - for us, the Danish straits.")]),
      p([t("Integration is deliberately small: a ~60-line Python bridge (websocket-client -> TCP socket, rewriting each message into our DMA CSV format) feeds the "), t("same", { italics: true, bold: true }), t(" Spark Streaming job the replay server already feeds. Nothing in the pipeline changes; the demo simply switches from recorded to live traffic.")]),
      btable(["Concern", "Answer"], [
        ["Cost / licence", "Free key; terms allow non-commercial and educational use - our exact case"],
        ["Lab has no internet?", "Fall back to the replay server; the job cannot tell the difference"],
        ["Volume", "One bounding box is a trickle - perfect for a 10-second micro-batch demo, not a load problem"],
        ["Demo moment", "Vessels moving live on screen; if one goes quiet mid-demo, the alarm logic is visibly the same code"],
      ], [2200, 6826]),
      gap(),

      // ================= 7. what we show on review day =================
      h1("7.  What we will show on review day"),
      p([t("The repository already contains and runs: the verified downloader, the Java MapReduce cleaning job, the Spark RDD detector suite, the SQL window-function layer, the streaming alarm, the Mongo serving layer, and every figure in this document (generators included). On the 16th we will walk mam through Figures 1-4, the worked examples of Section 2, the schema and quirks of Section 3, and the live-feed plan of Section 6.")]),

      // ================= references =================
      h1("References"),
      p([t("[1] F. Paolo et al., \u201CSatellite mapping reveals extensive industrial activity at sea,\u201D Nature, 2024. nature.com/articles/s41586-023-06825-8")], { spacing: { after: 60 } }),
      p([t("[2] D. A. Kroodsma et al., \u201CRevealing the global longline fleet with satellite radar,\u201D Scientific Reports, 2022. nature.com/articles/s41598-022-23688-7")], { spacing: { after: 60 } }),
      p([t("[3] H. Welch et al., \u201CAI-based global monitoring of fishing vessels,\u201D One Earth, 2024. cell.com/one-earth")], { spacing: { after: 60 } }),
      p([t("[4] NOAA Fisheries, \u201CLearning more about dark fishing vessels\u2019 activities at sea\u201D (AIS disablement ~6% of fishing activity); Global Fishing Watch, AIS Gaps by Fleet and VIIRS dark-vessel research. globalfishingwatch.org")], { spacing: { after: 60 } }),
      p([t("[5] Danish Maritime Authority, historical AIS data (public S3 archive, aisdata.ais.dk), accessed December 2026.")], { spacing: { after: 60 } }),
      p([t("[6] aisstream.io, free real-time AIS WebSocket API (wss://streams.aisstream.io), accessed December 2026.")], { spacing: { after: 60 } }),
      p([t("[7] 22AIE312 Big Data Analytics, Course Project Handout, Amrita Vishwa Vidyapeetham, 2026.")], { spacing: { after: 60 } }),
      gap(),
      p([new TextRun({ text: "AI-use acknowledgement: drafting and code scaffolding were assisted by AI tools (ZCode, Gemini) under course policy; all facts about the dataset and services were re-verified against primary sources by the team.", font: HEAD_FONT, size: 17, italics: true, color: MUTED })]),
    ],
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("docs/Zeroth_Review_Detailed_Explanation.docx", buf);
  console.log("wrote docs/Zeroth_Review_Detailed_Explanation.docx");
});
