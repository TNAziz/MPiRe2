const fs = require("fs");
const path = require("path");
const docx = require(path.join(process.env.APPDATA, "npm", "node_modules", "docx"));

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, PageNumber, TabStopType, TabStopPosition,
  LevelFormat, PageBreak
} = docx;

// ── Constants ──────────────────────────────────────────────────────────
const FONT = "Times New Roman";
const BODY_SIZE = 22;       // 11pt in half-points
const HEADER_SIZE = 24;     // 12pt
const TITLE_SIZE = 28;      // 14pt
const TABLE_SIZE = 20;      // 10pt
const SMALL_SIZE = 18;      // 9pt
const PAGE_W = 12240;       // US Letter width DXA
const PAGE_H = 15840;
const MARGIN = 1440;        // 1 inch
const CONTENT_W = PAGE_W - 2 * MARGIN; // 9360

const border = { style: BorderStyle.SINGLE, size: 1, color: "999999" };
const borders = { top: border, bottom: border, left: border, right: border };
const cellMargins = { top: 40, bottom: 40, left: 80, right: 80 };
const headerShading = { fill: "D9E2F3", type: ShadingType.CLEAR };

// ── Helpers ────────────────────────────────────────────────────────────
function bodyP(children, opts = {}) {
  return new Paragraph({
    spacing: { after: 120, line: 240 },
    alignment: AlignmentType.JUSTIFIED,
    ...opts,
    children: Array.isArray(children) ? children : [new TextRun({ text: children, font: FONT, size: BODY_SIZE })],
  });
}

function bodyRun(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: BODY_SIZE, ...opts });
}

function italicRun(text, opts = {}) {
  return bodyRun(text, { italics: true, ...opts });
}

function boldRun(text, opts = {}) {
  return bodyRun(text, { bold: true, ...opts });
}

function supRun(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: BODY_SIZE, superScript: true, ...opts });
}

function subRun(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: BODY_SIZE, subScript: true, ...opts });
}

function sectionHeading(text) {
  return new Paragraph({
    spacing: { before: 360, after: 200 },
    children: [new TextRun({ text, font: FONT, size: HEADER_SIZE, bold: true })],
  });
}

function subHeading(text) {
  return new Paragraph({
    spacing: { before: 240, after: 120 },
    children: [new TextRun({ text, font: FONT, size: BODY_SIZE, bold: true, italics: true })],
  });
}

// Equation: centered text with right-aligned equation number
function equation(parts, eqNum) {
  const children = [...parts];
  children.push(new TextRun({ text: "\t[" + eqNum + "]", font: FONT, size: BODY_SIZE }));
  return new Paragraph({
    spacing: { before: 120, after: 120 },
    alignment: AlignmentType.CENTER,
    tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
    indent: { left: 720, right: 720 },
    children,
  });
}

// Table helpers
function tCell(children, width, isHeader = false, opts = {}) {
  const pChildren = Array.isArray(children) ? children :
    [new TextRun({ text: String(children), font: FONT, size: TABLE_SIZE, bold: isHeader })];
  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    margins: cellMargins,
    shading: isHeader ? headerShading : undefined,
    verticalAlign: "center",
    ...opts,
    children: [new Paragraph({
      alignment: isHeader ? AlignmentType.CENTER : (opts.align || AlignmentType.LEFT),
      spacing: { after: 0, line: 240 },
      children: pChildren,
    })],
  });
}

function tCellCenter(children, width, isHeader = false) {
  return tCell(children, width, isHeader, { align: AlignmentType.CENTER });
}

function makeTable(colWidths, headerTexts, rows) {
  const totalW = colWidths.reduce((a, b) => a + b, 0);
  const headerRow = new TableRow({
    children: headerTexts.map((t, i) => tCell(t, colWidths[i], true)),
  });
  const dataRows = rows.map(row =>
    new TableRow({
      children: row.map((cell, i) => {
        if (Array.isArray(cell)) {
          return tCell(cell, colWidths[i]);
        }
        return tCell(String(cell), colWidths[i]);
      }),
    })
  );
  return new Table({
    width: { size: totalW, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [headerRow, ...dataRows],
  });
}

function tableCaption(text) {
  return new Paragraph({
    spacing: { before: 240, after: 80 },
    children: [
      new TextRun({ text: text.split(".")[0] + ".", font: FONT, size: BODY_SIZE, bold: true }),
      new TextRun({ text: " " + text.split(". ").slice(1).join(". "), font: FONT, size: BODY_SIZE }),
    ],
  });
}

function emptyLine() {
  return new Paragraph({ spacing: { after: 0 }, children: [] });
}

// ── Build Document ─────────────────────────────────────────────────────
const children = [];

// TITLE
children.push(new Paragraph({
  spacing: { after: 120 },
  alignment: AlignmentType.CENTER,
  children: [new TextRun({ text: "Supplemental Information", font: FONT, size: TITLE_SIZE, bold: true })],
}));
children.push(new Paragraph({
  spacing: { after: 360 },
  alignment: AlignmentType.CENTER,
  children: [new TextRun({
    text: "Parameter Database Construction for Monte Carlo Uncertainty Analysis of Bioretention Cell Contaminant Transport",
    font: FONT, size: HEADER_SIZE, bold: true
  })],
}));

// ═══════════════ S1. DATABASE STRUCTURE AND SCOPE ═══════════════
children.push(sectionHeading("S1. Database Structure and Scope"));

children.push(bodyP([
  bodyRun("The MPiRe2 bioretention transport model simulates pollutant fate and transport through layered filter media under variable hydraulic loading. To support Monte Carlo (MC) uncertainty analysis, we constructed a structured parameter database covering 17 contaminants, 6 media types, and 10 transport/fate parameters, totaling 732 entries. Each entry stores a central value, a probability distribution with fitted parameters, provenance metadata, and a reliability score. The database is maintained as a version-controlled CSV with a JSON schema enforcing field types and allowed values."),
]));

children.push(subHeading("S1.1 Contaminants"));
children.push(bodyP([
  bodyRun("The 17 contaminants span five classes relevant to urban stormwater: pesticides (Atrazine, Bifenthrin, Carbendazim, Fipronil, Pentachlorophenol), polycyclic aromatic hydrocarbons (Benzo[a]pyrene, Fluoranthene, Pyrene), plasticizers and flame retardants (DEHP, TCPP), stimulants (Caffeine), metals (Cadmium, Copper, Lead, Nickel, Zinc), and nutrients (soluble reactive phosphorus, SRP). This suite captures a representative range of hydrophobicity, charge, degradability, and sorption behavior encountered in bioretention design."),
]));

children.push(subHeading("S1.2 Media types"));
children.push(bodyP([
  bodyRun("Six media types represent common bioretention configurations: Base (standard bioretention sand/loamy sand), Biochar (pyrolyzed biomass amendment), Granular Activated Carbon (GAC), Iron Filings (zero-valent iron for metal removal), Wood Chip (carbon source for denitrification), and Zeolite (clinoptilolite for ammonium exchange). Each contaminant-media combination carries the full set of 10 parameters."),
]));

children.push(subHeading("S1.3 Parameters"));
children.push(bodyP([
  bodyRun("The 10 parameters and their units are: sorption partition coefficient "),
  italicRun("K"),
  subRun("d"),
  bodyRun(" (L/kg); biodegradation half-life "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(" (d); kinetic sorption rate coefficient "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" (s"),
  supRun("\u22121"),
  bodyRun("); volatilization rate "),
  italicRun("K"),
  subRun("vol"),
  bodyRun(" (d"),
  supRun("\u22121"),
  bodyRun("); molecular diffusion coefficient "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" (m"),
  supRun("2"),
  bodyRun(" s"),
  supRun("\u22121"),
  bodyRun("); dissolved background concentration "),
  italicRun("c"),
  subRun("Back"),
  bodyRun(" (mg/L); sorbed background concentration "),
  italicRun("s"),
  subRun("k,Back"),
  bodyRun(" (mg/kg); and three plant uptake parameters for SRP only ("),
  italicRun("CPU"),
  subRun("min"),
  bodyRun(", "),
  italicRun("I"),
  subRun("max"),
  bodyRun(", "),
  italicRun("K"),
  subRun("m"),
  bodyRun(")."),
]));

children.push(subHeading("S1.4 Provenance and reliability tracking"));
children.push(bodyP([
  bodyRun("Each database entry records: the estimation method and tool used, date added and last modified, review status (original, draft, reviewed, or accepted), literature references with DOIs, and a five-tier reliability score. The reliability tiers are: (1) direct measurement in bioretention media; (2) analogous measurement in the same contaminant with similar media; (3) literature synthesis combining multiple independent sources; (4) model estimation from empirical correlations or quantitative structure-activity relationships; and (5) expert judgment or undocumented estimate."),
]));

// ═══════════════ S2. MOLECULAR DIFFUSION ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("S2. Molecular Diffusion Coefficient Estimation"));

children.push(bodyP([
  bodyRun("Molecular diffusion coefficients ("),
  italicRun("D"),
  subRun("m"),
  bodyRun(") govern the rate of diffusive transport and appear in the Schmidt number used to estimate mass-transfer coefficients (Section S5). We estimated "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" for all 17 contaminants using published ionic diffusion data for metals and the Wilke-Chang correlation for organics."),
]));

children.push(subHeading("S2.1 Ionic diffusion coefficients (metals and SRP)"));
children.push(bodyP([
  bodyRun("For the five metals and SRP, we adopted published infinite-dilution ionic diffusion coefficients at 25\u00B0C from Li and Gregory (1974) (Table S1). These values represent the dominant dissolved species under circumneutral pH conditions typical of bioretention influent."),
]));

// Table S1
children.push(tableCaption("Table S1. Ionic diffusion coefficients at 25\u00B0C in water (Li and Gregory, 1974)."));
children.push(makeTable(
  [2000, 3000, 4360],
  ["Ion", "Contaminant", "Dm (m\u00B2/s)"],
  [
    ["Cd\u00B2\u207A", "Cadmium", "7.17 \u00D7 10\u207B\u00B9\u2070"],
    ["Cu\u00B2\u207A", "Copper", "7.33 \u00D7 10\u207B\u00B9\u2070"],
    ["Pb\u00B2\u207A", "Lead", "9.45 \u00D7 10\u207B\u00B9\u2070"],
    ["Ni\u00B2\u207A", "Nickel", "6.79 \u00D7 10\u207B\u00B9\u2070"],
    ["Zn\u00B2\u207A", "Zinc", "7.03 \u00D7 10\u207B\u00B9\u2070"],
    ["HPO\u2084\u00B2\u207B", "SRP", "8.46 \u00D7 10\u207B\u00B9\u2070"],
  ]
));

children.push(subHeading("S2.2 Wilke-Chang equation (organic contaminants)"));
children.push(bodyP([
  bodyRun("For the 11 organic contaminants, we estimated "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" using the Wilke-Chang correlation (Wilke and Chang, 1955):"),
]));

// Equation S1
children.push(equation([
  italicRun("D"),
  subRun("AB"),
  bodyRun(" = 7.4 \u00D7 10"),
  supRun("\u22128"),
  bodyRun(" (\u03C6 "),
  italicRun("M"),
  subRun("B"),
  bodyRun(")"),
  supRun("0.5"),
  italicRun(" T"),
  bodyRun(" / (\u03BC "),
  italicRun("V"),
  subRun("A"),
  supRun("0.6"),
  bodyRun(")"),
], "S1"));

children.push(bodyP([
  bodyRun("where "),
  italicRun("D"),
  subRun("AB"),
  bodyRun(" is the diffusion coefficient of solute A in solvent B (cm\u00B2/s), \u03C6 is the solvent association factor (2.6 for water), "),
  italicRun("M"),
  subRun("B"),
  bodyRun(" is the molecular weight of the solvent (18.015 g/mol for water), "),
  italicRun("T"),
  bodyRun(" is absolute temperature (298.15 K), \u03BC is solvent dynamic viscosity (0.8904 cP at 25\u00B0C), and "),
  italicRun("V"),
  subRun("A"),
  bodyRun(" is the LeBas molar volume of the solute (cm\u00B3/mol). Results were converted to m\u00B2/s by multiplying by 10"),
  supRun("\u22124"),
  bodyRun(". Molecular weights were obtained from PubChem; LeBas molar volumes were computed by the LeBas additive group contribution method (Poling et al., 2001)."),
]));

// Table S2
children.push(tableCaption("Table S2. Organic contaminant properties and estimated molecular diffusion coefficients."));
children.push(makeTable(
  [2400, 1800, 2760, 2400],
  ["Contaminant", "MW (g/mol)", "LeBas VA (cm\u00B3/mol)", "Dm (m\u00B2/s)"],
  [
    ["Atrazine", "215.7", "212.6", "6.81 \u00D7 10\u207B\u00B9\u2070"],
    ["Benzo[a]pyrene", "252.3", "219.0", "6.65 \u00D7 10\u207B\u00B9\u2070"],
    ["Bifenthrin", "422.9", "415.4", "4.27 \u00D7 10\u207B\u00B9\u2070"],
    ["Caffeine", "194.2", "168.4", "8.03 \u00D7 10\u207B\u00B9\u2070"],
    ["Carbendazim", "191.2", "171.6", "7.93 \u00D7 10\u207B\u00B9\u2070"],
    ["DEHP", "390.6", "428.8", "4.14 \u00D7 10\u207B\u00B9\u2070"],
    ["Fipronil", "437.1", "282.4", "5.42 \u00D7 10\u207B\u00B9\u2070"],
    ["Fluoranthene", "202.3", "183.6", "7.49 \u00D7 10\u207B\u00B9\u2070"],
    ["Pentachlorophenol", "266.3", "175.4", "7.79 \u00D7 10\u207B\u00B9\u2070"],
    ["Pyrene", "202.3", "183.6", "7.49 \u00D7 10\u207B\u00B9\u2070"],
    ["TCPP", "327.6", "304.2", "5.15 \u00D7 10\u207B\u00B9\u2070"],
  ]
));

children.push(bodyP([
  bodyRun("We assigned each "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" value a uniform distribution spanning \u00B120% of the point estimate, i.e., U(0.8"),
  italicRun("D"),
  subRun("m"),
  bodyRun(", 1.2"),
  italicRun("D"),
  subRun("m"),
  bodyRun("), yielding CV = 0.115. This range captures the reported accuracy of the Wilke-Chang method for organic solutes in water (Poling et al., 2001). All "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" entries received reliability score 4 (model estimation). Because "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" is an intrinsic property of the solute-solvent pair, the same value applies across all six media for a given contaminant."),
]));

// ═══════════════ S3. LITERATURE SEARCH ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("S3. Literature Search and Value Extraction"));

children.push(bodyP([
  bodyRun("We conducted a systematic search of the peer-reviewed literature and open-access databases to populate "),
  italicRun("K"),
  subRun("d"),
  bodyRun(", "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(", "),
  italicRun("K"),
  subRun("vol"),
  bodyRun(", and "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" entries with empirical values and probability distributions."),
]));

children.push(subHeading("S3.1 Search protocol"));
children.push(bodyP([
  bodyRun("We executed structured queries for each contaminant-parameter combination across Google Scholar, EPA ECOTOX, PubChem, and ATSDR toxicological profiles. Queries were constructed from parameter-specific templates that progressively broadened the search scope. For example, "),
  italicRun("K"),
  subRun("d"),
  bodyRun(' queries followed the form: "[contaminant] partition coefficient OR Kd OR sorption coefficient [media] bioretention OR biofilter OR stormwater," broadening to "soil OR sediment" when bioretention-specific data were unavailable. Contaminant synonyms (e.g., "benzo(a)pyrene" for Benzo[a]pyrene, "orthophosphate" for SRP) and media synonyms (e.g., "sandy soil" and "loamy sand" for Base media) expanded coverage.'),
]));

children.push(bodyP([
  bodyRun("Each candidate value received a relevance score from 1 to 5: (5) exact contaminant-media match in a bioretention or biofilter study; (4) same contaminant in analogous media; (3) same contaminant class in a relevant environmental context; (2) related compound or dissimilar media; (1) tangentially related. Only values scoring 3 or above were retained for distribution fitting. The search yielded 723 candidate values from over 200 unique sources, of which approximately 620 passed the relevance threshold."),
]));

children.push(subHeading("S3.2 Media mapping"));
children.push(bodyP([
  bodyRun('Literature-reported media types were mapped to the six database categories using a controlled vocabulary. "Sand," "sandy soil," "loamy sand," "sandy loam," "loam," "bioretention soil," "bioretention media," and "filter media" all mapped to Base. "Clinoptilolite" and "natural zeolite" mapped to Zeolite. "Zero-valent iron" and "ZVI" mapped to Iron Filings. Unmapped media types were assigned to Base when they described generic soil or stormwater conditions.'),
]));

children.push(subHeading("S3.3 Unit normalization"));
children.push(bodyP([
  bodyRun("All extracted values were converted to database-standard units before aggregation. Key conversion factors included: "),
  italicRun("K"),
  subRun("d"),
  bodyRun(" (mL/g \u2192 L/kg, factor 1.0; L/g \u2192 L/kg, factor 1000); "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(" (hours \u2192 days, factor 1/24; weeks \u2192 days, factor 7); "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" (min"),
  supRun("\u22121"),
  bodyRun(" \u2192 s"),
  supRun("\u22121"),
  bodyRun(", factor 1/60; h"),
  supRun("\u22121"),
  bodyRun(" \u2192 s"),
  supRun("\u22121"),
  bodyRun(", factor 1/3600); "),
  italicRun("c"),
  subRun("Back"),
  bodyRun(" (\u03BCg/L \u2192 mg/L, factor 0.001; ng/L \u2192 mg/L, factor 10"),
  supRun("\u22126"),
  bodyRun("). Negative values for strictly non-negative parameters were rejected."),
]));

// ═══════════════ S4. DISTRIBUTION FITTING ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("S4. Distribution Fitting"));

children.push(bodyP([
  bodyRun("We assigned probability distributions to each parameter entry using a decision tree governed by sample size "),
  italicRun("n"),
  bodyRun(" (the number of independent literature values for a given contaminant-media-parameter combination)."),
]));

children.push(subHeading("S4.1 Decision tree"));
// Table S3
children.push(tableCaption("Table S3. Distribution fitting decision tree."));
children.push(makeTable(
  [1600, 3760, 4000],
  ["Sample size", "Distribution method", "Rationale"],
  [
    ["n \u2265 10", "Fit lognormal and normal by MLE; select by AIC", "Sufficient data to discriminate distribution shape"],
    ["3 \u2264 n < 10", "Lognormal by MLE; bootstrap 95% CIs (1000 resamples)", "Lognormal preferred for parameters spanning orders of magnitude; bootstrap addresses small-sample uncertainty"],
    ["n = 2", "Uniform(min, max)", "Insufficient data to estimate shape; uniform is maximally uninformative between bounds"],
    ["n = 1", "Lognormal with class-average CV", "Single observation anchors the mean; class-average CV provides spread"],
    ["n = 0", "Proxy from Base media with doubled CV", "No direct data; inflated uncertainty reflects the transfer assumption"],
  ]
));

children.push(subHeading("S4.2 Lognormal parameterization"));
children.push(bodyP([
  bodyRun("For lognormal distributions, param1 = \u03BC"),
  subRun("ln"),
  bodyRun(" (mean of the natural logarithm) and param2 = \u03C3"),
  subRun("ln"),
  bodyRun(" (standard deviation of the natural logarithm). When constructed from a point estimate and coefficient of variation (CV):"),
]));

// Equations S2 and S3
children.push(equation([
  bodyRun("\u03C3"),
  subRun("ln"),
  supRun("2"),
  bodyRun(" = ln(1 + CV"),
  supRun("2"),
  bodyRun(")"),
], "S2"));

children.push(equation([
  bodyRun("\u03BC"),
  subRun("ln"),
  bodyRun(" = ln("),
  italicRun("x\u0304"),
  bodyRun(") \u2212 \u03C3"),
  subRun("ln"),
  supRun("2"),
  bodyRun(" / 2"),
], "S3"));

children.push(bodyP([
  bodyRun("where "),
  italicRun("x\u0304"),
  bodyRun(" is the arithmetic mean (or the single observed value when "),
  italicRun("n"),
  bodyRun(" = 1)."),
]));

children.push(subHeading("S4.3 Class-average coefficients of variation"));
children.push(bodyP([
  bodyRun("For "),
  italicRun("n"),
  bodyRun(" = 1 entries, we computed class-average CVs from well-characterized entries ("),
  italicRun("n"),
  bodyRun(" \u2265 5) within each parameter class (Table S4). These CVs reflect the inherent variability observed across the database for each parameter type."),
]));

// Table S4
children.push(tableCaption("Table S4. Class-average coefficients of variation for single-observation entries."));
children.push(makeTable(
  [2000, 2000, 5360],
  ["Parameter", "Class-average CV", "Basis"],
  [
    ["Kd", "0.6", "Moderate variability across soil types and organic carbon content"],
    ["t1/2,bio", "1.0", "Wide variability with redox, temperature, and microbial community"],
    ["\u03B1k", "0.7", "Dependent on both media properties and solute characteristics"],
    ["Kvol", "0.4", "Governed by Henry's law; moderate temperature dependence"],
    ["Dm", "0.15", "Well-constrained physical property"],
  ]
));

children.push(subHeading("S4.4 Model selection (n \u2265 10)"));
children.push(bodyP([
  bodyRun("For entries with "),
  italicRun("n"),
  bodyRun(" \u2265 10, we fit both normal and lognormal distributions by maximum likelihood estimation (MLE) and selected the model with the lower Akaike Information Criterion (AIC):"),
]));

// Equation S4
children.push(equation([
  bodyRun("AIC = 2"),
  italicRun("k"),
  bodyRun(" \u2212 2 ln("),
  italicRun("L\u0302"),
  bodyRun(")"),
], "S4"));

children.push(bodyP([
  bodyRun("where "),
  italicRun("k"),
  bodyRun(" = 2 (number of estimated parameters for both distributions) and "),
  italicRun("L\u0302"),
  bodyRun(" is the maximized likelihood. We verified goodness-of-fit with the Kolmogorov-Smirnov test at \u03B1 = 0.05."),
]));

children.push(subHeading("S4.5 Proxy values for specialty media"));
children.push(bodyP([
  bodyRun("When no literature values were available for a specialty media (Biochar, GAC, Iron Filings, Wood Chip, or Zeolite) but Base media values existed, we assigned the Base distribution parameters with doubled CV (and correspondingly doubled \u03C3"),
  subRun("ln"),
  bodyRun(" for lognormal distributions). These entries received reliability score 5 and a note identifying them as proxy values. This approach is conservative: it preserves the central tendency from the best available data while inflating the spread to acknowledge the transfer assumption."),
]));

// ═══════════════ S5. KINETIC SORPTION RATE ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("S5. Kinetic Sorption Rate Estimation"));

children.push(bodyP([
  bodyRun("The kinetic sorption rate coefficient "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" was the weakest-constrained parameter in the database, with only 25 relevant literature values from the initial search. We implemented a combined estimation strategy with three components: (a) direct extraction of literature-reported rate constants, (b) a mechanistic upper-bound estimate from film mass-transfer theory, and (c) a comparison framework to flag discrepancies."),
]));

children.push(subHeading("S5.1 Literature value extraction"));
children.push(bodyP([
  bodyRun("We extracted "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" values from literature search excerpts using two approaches."),
]));

children.push(bodyP([
  italicRun("Pseudo-first-order (PFO) re-extraction. "),
  bodyRun("When sources reported a pseudo-first-order rate constant "),
  italicRun("k"),
  subRun("1"),
  bodyRun(" from batch kinetic experiments, we converted directly:"),
]));

// Equation S5
children.push(equation([
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" = "),
  italicRun("k"),
  subRun("1"),
  bodyRun(" / \u03C4"),
  subRun("unit"),
], "S5"));

children.push(bodyP([
  bodyRun("where \u03C4"),
  subRun("unit"),
  bodyRun(" is the unit conversion factor (60 for "),
  italicRun("k"),
  subRun("1"),
  bodyRun(" in min"),
  supRun("\u22121"),
  bodyRun(", 3600 for h"),
  supRun("\u22121"),
  bodyRun(", 86400 for d"),
  supRun("\u22121"),
  bodyRun(")."),
]));

children.push(bodyP([
  italicRun("Equilibrium-time inversion. "),
  bodyRun("When sources reported only the time to reach sorption equilibrium ("),
  italicRun("t"),
  subRun("eq"),
  bodyRun("), we estimated "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" by inverting the first-order approach to equilibrium:"),
]));

// Equation S6
children.push(equation([
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" = \u2212ln(1 \u2212 "),
  italicRun("f"),
  bodyRun(") / "),
  italicRun("t"),
  subRun("eq"),
], "S6"));

children.push(bodyP([
  bodyRun("where "),
  italicRun("f"),
  bodyRun(" is the fractional approach to equilibrium. We used "),
  italicRun("f"),
  bodyRun(' = 0.95 as the default, following the convention that "equilibrium" in batch sorption studies typically denotes 95% of the ultimate capacity. When a source stated a specific percentage (e.g., "90% removal within 30 min"), we used the stated fraction. A sanity filter rejected any extracted rate outside 10'),
  supRun("\u221210"),
  bodyRun(" to 1.0 s"),
  supRun("\u22121"),
  bodyRun(". This extraction recovered 24 data points (16 PFO direct, 7 equilibrium-time, 1 PFO from excerpt) across 11 contaminant-media combinations."),
]));

children.push(subHeading("S5.2 Mechanistic upper-bound estimation"));
children.push(bodyP([
  bodyRun("For all 102 contaminant-media combinations, we computed a mechanistic upper bound on "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" using the Wakao-Funazkri correlation for external film mass transfer in packed beds (Wakao and Funazkri, 1978):"),
]));

// Equations S7-S12
children.push(equation([
  bodyRun("Sh = 2 + 1.1 Re"),
  supRun("0.6"),
  bodyRun(" Sc"),
  supRun("1/3"),
], "S7"));

children.push(bodyP([
  bodyRun("where Sh is the Sherwood number, Re is the particle Reynolds number, and Sc is the Schmidt number, defined as:"),
]));

children.push(equation([
  bodyRun("Re = \u03C1"),
  subRun("w"),
  italicRun(" v d"),
  subRun("p"),
  bodyRun(" / \u03BC"),
], "S8"));

children.push(equation([
  bodyRun("Sc = \u03BC / (\u03C1"),
  subRun("w"),
  italicRun(" D"),
  subRun("m"),
  bodyRun(")"),
], "S9"));

children.push(bodyP([
  bodyRun("with \u03C1"),
  subRun("w"),
  bodyRun(" = 998.0 kg/m"),
  supRun("3"),
  bodyRun(" and \u03BC = 1.002 \u00D7 10"),
  supRun("\u22123"),
  bodyRun(" Pa\u00B7s (water at 20\u00B0C), "),
  italicRun("v"),
  bodyRun(" is the mean Darcy velocity (1.62 \u00D7 10"),
  supRun("\u22126"),
  bodyRun(" m/s, derived from the MPiRe2 hydraulic configuration), "),
  italicRun("d"),
  subRun("p"),
  bodyRun(" is the media grain diameter, and "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" is the molecular diffusion coefficient from Section S2."),
]));

children.push(bodyP([
  bodyRun("The film mass-transfer coefficient "),
  italicRun("k"),
  subRun("f"),
  bodyRun(" and the volumetric mass-transfer rate were then:"),
]));

children.push(equation([
  italicRun("k"),
  subRun("f"),
  bodyRun(" = Sh \u00B7 "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" / "),
  italicRun("d"),
  subRun("p"),
], "S10"));

children.push(equation([
  italicRun("a"),
  subRun("s"),
  bodyRun(" = 6(1 \u2212 \u03B5) / "),
  italicRun("d"),
  subRun("p"),
], "S11"));

children.push(equation([
  italicRun("\u03B1"),
  subRun("k,mech"),
  bodyRun(" = "),
  italicRun("k"),
  subRun("f"),
  bodyRun(" \u00B7 "),
  italicRun("a"),
  subRun("s"),
], "S12"));

children.push(bodyP([
  bodyRun("where "),
  italicRun("a"),
  subRun("s"),
  bodyRun(" is the specific surface area assuming spherical grains and \u03B5 is the bed porosity. Media properties are listed in Table S5."),
]));

// Table S5
children.push(tableCaption("Table S5. Media grain properties used for Sherwood correlation estimates."));
children.push(makeTable(
  [2000, 2300, 1800, 3260],
  ["Media", "Grain diameter dp (mm)", "Porosity \u03B5", "Description"],
  [
    ["Base", "0.5", "0.470", "Bioretention sand/loamy sand"],
    ["Biochar", "1.0", "0.400", "Pyrolyzed biomass, mid-range"],
    ["GAC", "1.5", "0.400", "Granular activated carbon"],
    ["Iron Filings", "0.5", "0.360", "Zero-valent iron granules"],
    ["Wood Chip", "5.0", "0.500", "Coarse wood chip mulch"],
    ["Zeolite", "1.5", "0.473", "Natural clinoptilolite"],
  ]
));

children.push(bodyP([
  bodyRun("This mechanistic estimate represents an upper bound on "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" because it accounts only for external film resistance. In practice, intraparticle diffusion through microporous sorbents (particularly GAC, biochar, and zeolite) often controls the overall sorption rate, yielding observed "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" values one or more orders of magnitude below the film-transfer limit (Crittenden et al., 2012)."),
]));

children.push(subHeading("S5.3 Combined strategy and database update policy"));
children.push(bodyP([
  bodyRun("We combined the literature and mechanistic estimates using three decision rules:"),
]));

children.push(bodyP([
  bodyRun("(1) "),
  italicRun("Literature-supported entries"),
  bodyRun(" ("),
  italicRun("n"),
  subRun("lit"),
  bodyRun(" \u2265 1). We used the geometric mean of literature values as the best estimate. When the literature and mechanistic estimates agreed within one order of magnitude (|log"),
  subRun("10"),
  bodyRun("(lit/mech)| < 1.0), we assigned the literature value with reliability 3 (if "),
  italicRun("n"),
  bodyRun(" \u2265 3) or 4 (if "),
  italicRun("n"),
  bodyRun(" < 3). When they disagreed by more than one order of magnitude, we retained the literature value but flagged the entry (reliability 5) for manual review."),
]));

children.push(bodyP([
  bodyRun("(2) "),
  italicRun("Undocumented entries"),
  bodyRun(" (existing reliability = 5, no literature). We replaced the existing value with the mechanistic upper-bound estimate (reliability 4)."),
]));

children.push(bodyP([
  bodyRun("(3) "),
  italicRun("Previously documented entries"),
  bodyRun(" (existing reliability \u2264 4, no new literature). We preserved the existing value and appended the mechanistic upper bound to the metadata as a physical consistency check."),
]));

children.push(bodyP([
  bodyRun("This approach yielded 11 literature-updated entries, 14 mechanistic replacements (formerly undocumented), and 77 metadata-only updates. Five contaminant-media combinations were flagged for disagreement exceeding one order of magnitude. All five showed literature values below the mechanistic upper bound, consistent with intraparticle-diffusion control in strongly sorbing systems (Benzo[a]pyrene, Bifenthrin, Fluoranthene, and SRP on Base or Iron Filings media)."),
]));

// ═══════════════ S6. DOMAIN-SPECIFIC ASSIGNMENTS ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("S6. Domain-Specific Parameter Assignments"));

children.push(subHeading("S6.1 Background concentrations"));
children.push(bodyP([
  bodyRun("We set "),
  italicRun("c"),
  subRun("Back"),
  bodyRun(" = 0 mg/L and "),
  italicRun("s"),
  subRun("k,Back"),
  bodyRun(" = 0 mg/kg for all contaminant-media combinations. Bioretention cells use freshly installed engineered media with no prior contamination; literature-reported stormwater concentrations represent influent loading, not media background. These 204 entries received reliability score 1 (known boundary condition)."),
]));

children.push(subHeading("S6.2 Metal-specific constraints"));
children.push(bodyP([
  bodyRun("Metals do not biodegrade or volatilize under environmental conditions. We assigned "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(" = 10"),
  supRun("10"),
  bodyRun(" days (effectively infinite) and "),
  italicRun("K"),
  subRun("vol"),
  bodyRun(" = 0 for all five metals across all six media (60 entries total). These received reliability score 1 and review status \"reviewed.\""),
]));

// ═══════════════ S7. VALIDATION ═══════════════
children.push(sectionHeading("S7. Validation and Quality Assurance"));

children.push(subHeading("S7.1 Physical bounds checking"));
children.push(bodyP([
  bodyRun("We validated all database entries against physical bounds (Table S6). Entries outside these ranges were flagged for review."),
]));

// Table S6
children.push(tableCaption("Table S6. Physical bounds enforced during validation and Monte Carlo sampling."));
children.push(makeTable(
  [2400, 2000, 2000, 2960],
  ["Parameter", "Lower bound", "Upper bound", "Units"],
  [
    ["Dm", "10\u207B\u00B9\u00B9", "10\u207B\u2078", "m\u00B2/s"],
    ["Kd", "0", "10\u2077", "L/kg"],
    ["t1/2,bio", "0", "10\u00B9\u00B9", "d"],
    ["Kvol", "0", "10\u2078", "d\u207B\u00B9"],
    ["\u03B1k", "0", "10\u00B3", "s\u207B\u00B9"],
    ["cBack", "0", "10\u00B3", "mg/L"],
    ["skBack", "0", "10\u2076", "mg/kg"],
  ]
));

children.push(subHeading("S7.2 Distribution consistency"));
children.push(bodyP([
  bodyRun("For entries with assigned distributions, we verified internal consistency. Uniform distributions required param1 \u2264 param2 with the mean value near the midpoint. Lognormal distributions required \u03C3"),
  subRun("ln"),
  bodyRun(" \u2265 0 with the expected value exp(\u03BC"),
  subRun("ln"),
  bodyRun(" + \u03C3"),
  subRun("ln"),
  supRun("2"),
  bodyRun("/2) within one order of magnitude of the reported mean. Normal distributions required \u03C3 \u2265 0."),
]));

children.push(subHeading("S7.3 Cross-parameter consistency"));
children.push(bodyP([
  bodyRun("Three cross-parameter checks were applied. First, "),
  italicRun("D"),
  subRun("m"),
  bodyRun(" values were verified as identical across all six media for each contaminant (tolerance 1%), because molecular diffusion is independent of media type. Second, all metal entries were checked for "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(" \u2265 10"),
  supRun("7"),
  bodyRun(" d and "),
  italicRun("K"),
  subRun("vol"),
  bodyRun(" \u2264 10"),
  supRun("\u22126"),
  bodyRun(" d"),
  supRun("\u22121"),
  bodyRun(". Third, "),
  italicRun("c"),
  subRun("Back"),
  bodyRun(" and "),
  italicRun("s"),
  subRun("k,Back"),
  bodyRun(" were verified as zero across all entries."),
]));

children.push(subHeading("S7.4 Comparison against original database"));
children.push(bodyP([
  bodyRun("We compared all updated entries against the original database values. Changes within one order of magnitude (73% of entries) were accepted. Changes between one and two orders of magnitude (6%) were flagged for manual review. Changes exceeding two orders of magnitude (13%) were reverted to original values, consistent with EPA quality assurance guidance (EPA, 2002) and ASTM D5611, which recommend independent verification for parameter changes exceeding two orders of magnitude. The remaining 8% fell in the 3 to 10\u00D7 range and were accepted with documentation."),
]));

children.push(bodyP([
  bodyRun("Root causes of the extreme outliers included: unit confusion between Henry's law constants and first-order volatilization rates in "),
  italicRun("K"),
  subRun("vol"),
  bodyRun(" extractions; a unit error in a caffeine "),
  italicRun("\u03B1"),
  subRun("k"),
  bodyRun(" value (reported in d"),
  supRun("\u22121"),
  bodyRun(", extracted as s"),
  supRun("\u22121"),
  bodyRun("); and context mismatch between aerobic and anaerobic biodegradation conditions for DEHP "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun("."),
]));

// ═══════════════ S8. MC SAMPLING ═══════════════
children.push(sectionHeading("S8. Monte Carlo Sampling"));

children.push(bodyP([
  bodyRun("Parameter values were sampled from the fitted distributions for each realization of the Monte Carlo simulation:"),
]));

children.push(bodyP([
  boldRun("Uniform: "),
  bodyRun("Direct sampling from U(param1, param2)."),
]));

children.push(bodyP([
  boldRun("Normal: "),
  bodyRun("Truncated normal sampling between physical bounds (Table S6), with standardized truncation limits "),
  italicRun("a"),
  bodyRun(" = (lower \u2212 \u03BC)/\u03C3 and "),
  italicRun("b"),
  bodyRun(" = (upper \u2212 \u03BC)/\u03C3."),
]));

children.push(bodyP([
  boldRun("Lognormal: "),
  bodyRun("Sampling from LN(\u03BC"),
  subRun("ln"),
  bodyRun(", \u03C3"),
  subRun("ln"),
  bodyRun(") with upper-bound clipping."),
]));

children.push(bodyP([
  boldRun("No distribution: "),
  bodyRun("Deterministic value (mean)."),
]));

children.push(bodyP([
  bodyRun("The default configuration generated 1000 realizations with a fixed random seed (42) for reproducibility. Physical bounds enforced during sampling matched those in Table S6."),
]));

// ═══════════════ S9. DATABASE SUMMARY ═══════════════
children.push(sectionHeading("S9. Database Summary"));

children.push(bodyP([
  bodyRun("Table S7 summarizes the database state before and after the parameter estimation campaign."),
]));

// Table S7
children.push(tableCaption("Table S7. Database coverage before and after parameter estimation."));
children.push(makeTable(
  [4200, 2580, 2580],
  ["Metric", "Original", "Updated"],
  [
    ["Total entries", "732", "732"],
    ["Entries with probability distribution", "353 (48%)", "491 (67%)"],
    ["Effective coverage (distribution + justified fixed)", "353 (48%)", "725 (99%)"],
    ["Reliability score 1\u20133 (well-supported)", "232 (32%)", "290 (40%)"],
    ["True data gaps", "~379", "7"],
  ]
));

children.push(bodyP([
  bodyRun("The seven remaining gaps are "),
  italicRun("t"),
  subRun("1/2,bio"),
  bodyRun(" values for SRP across all six media types and TCPP in Base media. SRP is inorganic phosphorus; its removal from solution occurs through precipitation and biological uptake rather than conventional biodegradation, making a half-life parameterization conceptually inappropriate. TCPP is an emerging flame retardant contaminant with limited published environmental fate data."),
]));

// ═══════════════ REFERENCES ═══════════════
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(sectionHeading("References"));

const refs = [
  "Crittenden, J.C., Trussell, R.R., Hand, D.W., Howe, K.J., Tchobanoglous, G. (2012). MWH's Water Treatment: Principles and Design, 3rd ed. John Wiley & Sons, Hoboken, NJ.",
  "EPA (2002). Guidance on Quality Assurance Project Plans (EPA QA/G-5). EPA/240/R-02/009. U.S. Environmental Protection Agency, Washington, DC.",
  "Li, Y.-H., Gregory, S. (1974). Diffusion of ions in sea water and in deep-sea sediments. Geochimica et Cosmochimica Acta 38(5), 703\u2013714.",
  "Poling, B.E., Prausnitz, J.M., O'Connell, J.P. (2001). The Properties of Gases and Liquids, 5th ed. McGraw-Hill, New York.",
  "Wakao, N., Funazkri, T. (1978). Effect of fluid dispersion coefficients on particle-to-fluid mass transfer coefficients in packed beds. Chemical Engineering Science 33(10), 1375\u20131384.",
  "Wilke, C.R., Chang, P. (1955). Correlation of diffusion coefficients in dilute solutions. AIChE Journal 1(2), 264\u2013270.",
];

refs.forEach((ref, i) => {
  children.push(new Paragraph({
    spacing: { after: 80 },
    indent: { left: 360, hanging: 360 },
    children: [
      new TextRun({ text: `[${i + 1}] `, font: FONT, size: BODY_SIZE }),
      new TextRun({ text: ref, font: FONT, size: BODY_SIZE }),
    ],
  }));
});

// ── Assemble document ──────────────────────────────────────────────────
const doc = new Document({
  styles: {
    default: {
      document: {
        run: { font: FONT, size: BODY_SIZE },
      },
    },
  },
  sections: [{
    properties: {
      page: {
        size: { width: PAGE_W, height: PAGE_H },
        margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          children: [new TextRun({
            text: "Supplemental Information: Parameter Database Methods",
            font: FONT, size: SMALL_SIZE, italics: true, color: "666666",
          })],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "S-", font: FONT, size: SMALL_SIZE }),
            new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: SMALL_SIZE }),
          ],
        })],
      }),
    },
    children,
  }],
});

// ── Write ──────────────────────────────────────────────────────────────
const outPath = path.resolve(__dirname, "SI_Parameter_Database_Methods.docx");
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(outPath, buffer);
  console.log("Written:", outPath);
}).catch(err => {
  console.error("Error:", err);
  process.exit(1);
});
