"""
Generate Word document from the parameter database plan.
"""
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

doc = Document()

# -- Page setup --
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

# -- Style defaults --
style = doc.styles['Normal']
font = style.font
font.name = 'Arial'
font.size = Pt(11)
font.color.rgb = RGBColor(0x33, 0x33, 0x33)

for level in range(1, 4):
    hs = doc.styles[f'Heading {level}']
    hs.font.name = 'Arial'
    hs.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)

doc.styles['Heading 1'].font.size = Pt(18)
doc.styles['Heading 2'].font.size = Pt(14)
doc.styles['Heading 3'].font.size = Pt(12)

# ============================================================
# TITLE
# ============================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('Publication-Ready Parameter Database\nfor MPiRe2')
run.bold = True
run.font.size = Pt(24)
run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)
run.font.name = 'Arial'

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('Implementation Plan')
run.font.size = Pt(14)
run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
run.font.name = 'Arial'

doc.add_paragraph()  # spacer

# ============================================================
# CONTEXT
# ============================================================
doc.add_heading('Context', level=1)

p = doc.add_paragraph()
p.add_run('The current parameter database (').font.name = 'Arial'
r = p.add_run('data/parameters/MPiRe contam summary v050825.xlsx')
r.italic = True
r.font.name = 'Arial'
p.add_run(') has significant gaps that undermine Monte Carlo uncertainty analysis:').font.name = 'Arial'

gaps = [
    '52% of entries are fixed values with no distribution',
    '61% have no sample size; where recorded, most are n=1',
    'Dm, cBack, skBack are entirely deterministic (102 entries each)',
    'Metals have half the distribution coverage of organics',
    '107 entries are "undocumented estimates" (reliability=5)',
]
for g in gaps:
    doc.add_paragraph(g, style='List Bullet')

p = doc.add_paragraph()
r = p.add_run('Goal: ')
r.bold = True
r.font.name = 'Arial'
p.add_run('Build a publication-ready, defensible parameter set for all 17 contaminants across 6 media types, using literature and open-source estimation tools (no new lab/field experiments).').font.name = 'Arial'

# ============================================================
# PHASE 1
# ============================================================
doc.add_heading('Phase 1: Infrastructure (Week 1-2)', level=1)

doc.add_heading('1.1 Migrate Excel to version-controlled CSV', level=2)
items = [
    'New file: data/parameters/parameter_database.csv',
    'Add columns: value_median, cv, doi_list, estimation_method, estimation_tool, date_added, date_modified, review_status',
    'Archive original Excel as read-only reference',
    'New file: data/parameters/schema.json for validation',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('1.2 Database manager', level=2)
items = [
    'New file: tools/parameter_database/db_manager.py',
    'CRUD operations on the CSV, export to Excel (backward compat), export to contam.txt',
    'Gap analysis and quality summary methods',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('1.3 Formalize reliability scoring', level=2)

# Reliability table
table = doc.add_table(rows=6, cols=3)
table.style = 'Light Grid Accent 1'
table.alignment = WD_TABLE_ALIGNMENT.CENTER

headers = ['Score', 'Label', 'Criteria']
for i, h in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = h
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True
            run.font.name = 'Arial'
            run.font.size = Pt(10)

data = [
    ('1', 'Direct measurement', 'Lab/field measurement for this media-contaminant pair, n >= 3'),
    ('2', 'Analogous measurement', 'Measurement for closely analogous system, n >= 3'),
    ('3', 'Literature synthesis', 'Published peer-reviewed value(s), n >= 2'),
    ('4', 'Model estimation', 'QSAR or estimation tool with validated applicability domain'),
    ('5', 'Expert judgment', 'Single unreplicated source or assumption'),
]
for row_idx, (score, label, criteria) in enumerate(data, 1):
    table.rows[row_idx].cells[0].text = score
    table.rows[row_idx].cells[1].text = label
    table.rows[row_idx].cells[2].text = criteria
    for cell in table.rows[row_idx].cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(10)

doc.add_paragraph()

doc.add_heading('1.4 Automated quality report', level=2)
items = [
    'New file: tools/parameter_database/quality_report.py',
    'Coverage heatmap, gap matrix, reliability distribution, before/after comparison',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# PHASE 2
# ============================================================
doc.add_heading('Phase 2: Quick Wins \u2014 Estimation Tools (Week 2-3)', level=1)

doc.add_heading('2.1 Dm estimation (fills 102 entries in one step)', level=2)
items = [
    'New file: tools/parameter_database/estimate_dm.py',
    'Metals: published ionic diffusion coefficients (Li & Gregory 1974, CRC Handbook)',
    'Organics: Wilke-Chang equation using LeBas molar volumes',
    'Assign uniform(0.8\u00d7Dm, 1.2\u00d7Dm) reflecting ~20% method uncertainty',
    'Reliability = 4; same value across all 6 media per contaminant',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('2.2 EPA EPI Suite for organics', level=2)
items = [
    'Run EPI Suite v4.11 (free Windows app) for 12 organic contaminants using SMILES input',
    'Extract: Koc (KOCWIN), biodegradation estimates (BIOWIN), Henry\'s law constant (HENRYWIN)',
    'New file: tools/parameter_database/epi_suite_processor.py \u2014 parse output, map to database',
    'Flag domain applicability warnings (MW/structure outside training set)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('2.3 Kd estimation', level=2)
p = doc.add_paragraph()
r = p.add_run('Organics: ')
r.bold = True
r.font.name = 'Arial'
p.add_run('Kd = Koc \u00d7 foc using media-specific foc values. Assign lognormal with sigma = 0.5\u20131.0 log units (standard QSAR uncertainty). New file: tools/parameter_database/estimate_kd_from_koc.py').font.name = 'Arial'

p = doc.add_paragraph()
r = p.add_run('Metals: ')
r.bold = True
r.font.name = 'Arial'
p.add_run('Sauve et al. (2000) regression: log Kd = a + b\u00d7pH + c\u00d7log(OM%). Propagate uncertainty from pH and OM% ranges per media. New file: tools/parameter_database/estimate_metal_kd.py').font.name = 'Arial'

doc.add_heading('2.4 Trivial gap fills', level=2)
items = [
    'Metal halfbio \u2192 1e10 days (infinite; metals don\'t biodegrade)',
    'Metal Kvol \u2192 0 (metals don\'t volatilize)',
    'cBack/skBack \u2192 0 for clean media (documented assumption); literature search only for media known to leach (e.g., compost + phosphorus)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# PHASE 3
# ============================================================
doc.add_heading('Phase 3: Automated Literature Search with Claude Co-Work (Week 3-5)', level=1)

doc.add_paragraph(
    'The literature review is the most labor-intensive phase. We automate it using Claude Code\'s '
    'WebSearch and WebFetch tools, run as background agents that systematically work through the search matrix.'
)

doc.add_heading('3.1 Search matrix and query templates', level=2)
items = [
    'New file: tools/parameter_database/literature_search_config.py',
    'Defines the full search matrix: 17 contaminants \u00d7 parameters needing data (from gap report)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

p = doc.add_paragraph()
r = p.add_run('Per-parameter query templates:')
r.bold = True
r.font.name = 'Arial'

queries = [
    ('Kd', '"partition coefficient" OR "Kd" OR "sorption" [contaminant] [media] bioretention OR biofilter OR stormwater OR soil'),
    ('halfbio', '"half-life" OR "biodegradation rate" OR "first-order decay" [contaminant] soil aerobic'),
    ('alfak', '"sorption kinetics" OR "pseudo-second-order" OR "intraparticle diffusion" [contaminant] [media]'),
    ('Kvol', '"Henry\'s law constant" OR "volatilization" [contaminant] \u2192 calculate Kvol from H\''),
    ('Plant uptake', '"plant uptake" OR "phytoremediation" [contaminant] Michaelis-Menten (lowest priority)'),
]
for param, query in queries:
    p = doc.add_paragraph(style='List Bullet')
    r = p.add_run(f'{param}: ')
    r.bold = True
    r.font.name = 'Arial'
    r2 = p.add_run(query)
    r2.font.name = 'Arial'
    r2.font.size = Pt(9)

doc.add_paragraph('Also targets open databases: EPA ECOTOX, PubChem, SRC PhysProp, ATSDR toxicological profiles', style='List Bullet')

doc.add_heading('3.2 Automated search agent', level=2)
items = [
    'New file: tools/parameter_database/literature_search_agent.py',
    'For each gap in the search matrix:',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

sub_items = [
    'Executes WebSearch queries using the templates above',
    'Fetches accessible pages via WebFetch (abstracts, open-access papers, EPA databases)',
    'Extracts candidate parameter values with context (experimental conditions, media type, pH, temperature, measurement method)',
    'Records source URL, title, year, and relevant text excerpt',
    'Scores relevance: exact media match > analogous media > general soil',
]
for item in sub_items:
    p = doc.add_paragraph(item, style='List Bullet')
    p.paragraph_format.left_indent = Cm(2.5)

p = doc.add_paragraph()
r = p.add_run('Output format: ')
r.bold = True
r.font.name = 'Arial'
p.add_run('Structured CSV per contaminant-parameter with columns: value, units, media_reported, pH, temperature, method, source_title, source_url, year, relevance_score, excerpt').font.name = 'Arial'

doc.add_heading('3.3 Batch execution strategy', level=2)
items = [
    'Run searches as parallel Claude Co-Work background agents, grouped by contaminant',
    'Prototype first: run one contaminant (e.g., Copper) end-to-end to validate the approach',
    'Then batch remaining 16 contaminants, ~3-4 agents in parallel',
    'Total estimated: ~170 search tasks (17 contaminants \u00d7 ~10 parameter gaps each)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('3.4 Automation capabilities', level=2)

p = doc.add_paragraph()
r = p.add_run('What automation CAN extract well:')
r.bold = True
r.font.name = 'Arial'

items = [
    'Kd values (widely reported in sorption studies, often in abstracts/tables)',
    'Half-lives (EPA databases are open-access, Howard et al. handbooks indexed)',
    'Henry\'s law constants (PubChem, EPI Suite databases are open)',
    'Dm values (CRC Handbook values indexed online)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

p = doc.add_paragraph()
r = p.add_run('What still needs human review:')
r.bold = True
r.font.name = 'Arial'

items = [
    'Paywalled full-text papers \u2014 automation gets abstracts but not behind-paywall tables',
    'Judgment on whether experimental conditions match the bioretention system',
    'Resolving conflicting values from different sources',
    'Final accept/reject before values enter the master database',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('3.5 Human review workflow', level=2)
items = [
    'New file: tools/parameter_database/review_search_results.py',
    'Loads search results CSVs, presents candidates sorted by relevance score',
    'Reviewer marks each candidate: accept / reject / needs-full-text / flag-for-discussion',
    'Accepted values are staged for database entry with provenance metadata',
    'Generates data/parameters/review_tracker.csv',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('3.6 Priority order (by impact)', level=2)
priorities = [
    'Metals Kd across media (~30 entries needing improvement)',
    'halfbio for organics with gaps (37 entries)',
    'Kvol for organics with gaps (36 entries)',
    'alfak refinement (widespread low reliability)',
    'Plant uptake (CPUmin, Imax, Km) \u2014 lowest sensitivity, fill last',
]
for i, item in enumerate(priorities, 1):
    doc.add_paragraph(f'{i}. {item}')

# ============================================================
# PHASE 4
# ============================================================
doc.add_heading('Phase 4: Distribution Fitting (Week 4-6)', level=1)

doc.add_heading('4.1 Decision tree', level=2)

# Decision tree as a table
table = doc.add_table(rows=6, cols=2)
table.style = 'Light Grid Accent 1'
table.alignment = WD_TABLE_ALIGNMENT.CENTER

table.rows[0].cells[0].text = 'Sample Size'
table.rows[0].cells[1].text = 'Distribution Assignment'
for paragraph in table.rows[0].cells[0].paragraphs:
    for run in paragraph.runs:
        run.bold = True
        run.font.name = 'Arial'
        run.font.size = Pt(10)
for paragraph in table.rows[0].cells[1].paragraphs:
    for run in paragraph.runs:
        run.bold = True
        run.font.name = 'Arial'
        run.font.size = Pt(10)

dt_data = [
    ('n >= 20', 'Fit normal/lognormal/gamma/uniform; select by AIC + Q-Q plot'),
    ('3 <= n < 20', 'Default lognormal; bootstrap 95% CI on parameters'),
    ('n == 2', 'Uniform(min, max)'),
    ('n == 1', 'Lognormal with class-average CV:\nKd: CV=0.6, halfbio: CV=1.0, Dm: CV=0.15\nKvol: CV=0.4, alfak: CV=0.7\n(CVs derived from well-characterized entries)'),
    ('n == 0', 'Use estimation tool uncertainty (e.g., KOCWIN: sigma_ln ~ 0.7)'),
]
for row_idx, (size, assignment) in enumerate(dt_data, 1):
    table.rows[row_idx].cells[0].text = size
    table.rows[row_idx].cells[1].text = assignment
    for cell in table.rows[row_idx].cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(10)

doc.add_paragraph()

doc.add_heading('4.2 Distribution fitting tool', level=2)
items = [
    'New file: tools/parameter_database/distribution_fitter.py',
    'Accepts raw data or summary statistics',
    'Fits candidates via MLE, selects by AIC/BIC',
    'Handles left-censoring at detection limits',
    'Outputs diagnostic plots (histogram + PDF, Q-Q)',
    'Bootstrap CI for small samples',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('4.3 Correlation structure', level=2)
items = [
    'New file: tools/parameter_database/correlation_analysis.py',
    'Document key correlations: Kd\u2194alfak, Kd\u2194halfbio (hydrophobic organics), Kvol\u2194halfbio',
    'Implement Iman-Conover rank correlation for correlated Monte Carlo sampling',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# PHASE 5
# ============================================================
doc.add_heading('Phase 5: Enhanced Sampler & Integration (Week 5-7)', level=1)

doc.add_heading('5.1 Update existing sampler', level=2)
items = [
    'Modify: tools/parameter_sampling/pollutant_parameter_sampler.py',
    'Add gamma/Weibull distribution support',
    'Replace crude np.maximum(samples, 0) with proper truncated normal',
    'Point to new CSV instead of Excel',
    'Add correlated sampling option',
    'Track database version in sample metadata',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('5.2 MC input generator', level=2)
items = [
    'New file: tools/parameter_database/generate_mc_inputs.py',
    'Reads parameter_database.csv \u2192 generates MCStartingConditions2.csv for HPC runner',
    'Records random seed and database version for reproducibility',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# PHASE 6
# ============================================================
doc.add_heading('Phase 6: Validation (Week 6-8)', level=1)

doc.add_heading('6.1 Internal consistency checks', level=2)
items = [
    'New file: tools/parameter_database/validation_checks.py',
    'Automated assertions: Dm in [1e-11, 1e-8], Kd >= 0, metal halfbio > 1e7, metal Kvol = 0',
    'Media ordering check: generally GAC Kd >= Biochar Kd >= Base Kd for organics',
    'Distribution parameter consistency (param1/param2 consistent with avg)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('6.2 Monte Carlo plausibility', level=2)
doc.add_paragraph('Run 1000 MC simulations for 3 representative cases:')
items = [
    'Copper/Base (moderate Kd, no degradation)',
    'Atrazine/Base (low Kd, biodegradable, volatile)',
    'Pyrene/GAC (very high Kd, slow degradation)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')
doc.add_paragraph('Check: removal bounded 0-100%, median matches literature, mass balance < 0.01%')

doc.add_heading('6.3 Field data comparison', level=2)
items = [
    'Compare predictions to 3-5 published bioretention studies with known performance',
    'Candidates: Davis 2007 (Cu), Hatt et al. 2009 (metals, Melbourne), LeFevre et al. 2015 (PAHs)',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_heading('6.4 Sensitivity re-analysis', level=2)
items = [
    'Re-run OAT sensitivity with new distributions using existing analysis/run_contaminant_sensitivity.py',
    'Confirm poorly constrained parameters (reliability=5) aren\'t dominating output uncertainty',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# PHASE 7
# ============================================================
doc.add_heading('Phase 7: Publication Package (Week 7-8)', level=1)

doc.add_heading('Methods section content', level=2)
items = [
    'Database scope (17 contaminants \u00d7 6 media \u00d7 10 parameters)',
    'Data source hierarchy with reliability scoring definitions',
    'Literature review protocol (PRISMA-like flow)',
    'Estimation methods per parameter type with tool versions',
    'Distribution fitting decision tree',
    'Validation approach',
]
for i, item in enumerate(items, 1):
    doc.add_paragraph(f'{i}. {item}')

doc.add_heading('Supplementary tables', level=2)
items = [
    'S1: Complete parameter database with distributions, sources, reliability',
    'S2: Literature search summary per parameter type',
    'S3: EPI Suite results with domain applicability flags',
    'S4: Distribution fitting statistics',
    'S5: Predicted vs. observed removal for field studies',
]
for item in items:
    doc.add_paragraph(item, style='List Bullet')

# ============================================================
# FILE STRUCTURE
# ============================================================
doc.add_heading('Final File Structure', level=1)

files = [
    ('data/parameters/', ''),
    ('  parameter_database.csv', 'Master database (version-controlled)'),
    ('  schema.json', 'Validation schema'),
    ('  MPiRe_contam_summary_v050825_ORIGINAL.xlsx', 'Archived original'),
    ('  literature_reviews/', 'Per-contaminant-parameter markdown'),
    ('  search_results/', 'Raw search output CSVs'),
    ('  review_tracker.csv', 'Literature review progress'),
    ('', ''),
    ('tools/parameter_database/', ''),
    ('  db_manager.py', 'CSV CRUD + export'),
    ('  quality_report.py', 'Gap analysis + heatmaps'),
    ('  estimate_dm.py', 'Wilke-Chang / ionic diffusion'),
    ('  estimate_kd_from_koc.py', 'Organic Kd from EPI Suite Koc'),
    ('  estimate_metal_kd.py', 'Metal Kd from Sauve regressions'),
    ('  epi_suite_processor.py', 'Parse EPI Suite batch output'),
    ('  distribution_fitter.py', 'MLE fitting + diagnostics'),
    ('  correlation_analysis.py', 'Parameter correlations'),
    ('  validation_checks.py', 'Automated consistency checks'),
    ('  generate_mc_inputs.py', 'MC parameter set generator'),
    ('  literature_search_config.py', 'Search matrix + query templates'),
    ('  literature_search_agent.py', 'Automated WebSearch/WebFetch agent'),
    ('  review_search_results.py', 'Human review interface'),
    ('', ''),
    ('tools/parameter_sampling/', ''),
    ('  pollutant_parameter_sampler.py', 'Modified: new distributions, CSV source, correlations'),
]

table = doc.add_table(rows=len([f for f in files if f[0]]) + 1, cols=2)
table.style = 'Light Grid Accent 1'
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.rows[0].cells[0].text = 'File/Directory'
table.rows[0].cells[1].text = 'Purpose'
for paragraph in table.rows[0].cells[0].paragraphs:
    for run in paragraph.runs:
        run.bold = True
        run.font.name = 'Arial'
        run.font.size = Pt(9)
for paragraph in table.rows[0].cells[1].paragraphs:
    for run in paragraph.runs:
        run.bold = True
        run.font.name = 'Arial'
        run.font.size = Pt(9)

row_idx = 1
for filepath, purpose in files:
    if not filepath:
        continue
    table.rows[row_idx].cells[0].text = filepath
    table.rows[row_idx].cells[1].text = purpose
    for cell in table.rows[row_idx].cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(9)
    # Bold directory headers
    if purpose == '':
        for paragraph in table.rows[row_idx].cells[0].paragraphs:
            for run in paragraph.runs:
                run.bold = True
    row_idx += 1

doc.add_paragraph()

# ============================================================
# KEY RISKS
# ============================================================
doc.add_heading('Key Risks', level=1)

risks = [
    ('Sparse data for specialty media', 'Biochar, zeolite, iron filings have less literature than base soil. Mitigation: transfer functions from base Kd using media-specific foc/CEC ratios; accept reliability 4-5.'),
    ('EPI Suite domain limits', 'Some contaminants (TCPP, Fipronil, Bifenthrin) may be outside training set. Mitigation: check applicability warnings; fall back to direct literature.'),
    ('Reviewer scrutiny of n=1 distributions', 'Mitigation: decision tree explicitly documents how uncertainty is assigned using class-average CVs \u2014 standard practice in environmental modeling.'),
    ('Metal Kd pH dependence', 'Kd varies strongly with pH. Mitigation: document pH assumptions per media; include pH uncertainty in distribution width.'),
    ('Automated search limitations', 'WebSearch/WebFetch cannot access paywalled full-text papers. Mitigation: automation identifies papers and extracts available content; human reviewer follows up on paywalled sources. Many key databases (EPA ECOTOX, PubChem, ATSDR) are fully open-access.'),
    ('Extraction accuracy', 'Automated extraction may misinterpret values or units. Mitigation: all automated results go through human review before entering the database; relevance scoring helps prioritize review effort.'),
]

for title_text, desc in risks:
    p = doc.add_paragraph()
    r = p.add_run(f'{title_text}: ')
    r.bold = True
    r.font.name = 'Arial'
    p.add_run(desc).font.name = 'Arial'

# Save
output_path = r'C:\Users\tnaziz\Documents\Co-Work\PROJECTS\MPiRe2\docs\parameter_database_plan.docx'
doc.save(output_path)
print(f'Saved to {output_path}')
