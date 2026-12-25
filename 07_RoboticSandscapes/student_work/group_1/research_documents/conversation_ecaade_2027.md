# eCAADe 2027 abstract: conversation record

24-25 December 2026. Written by Claude on request. Paths start from `07_RoboticSandscapes/student_work/group_1/`.

## 1. Start here

- **Status:** the abstract in `research_documents/ecaade_2027.md` (version 3) is ready to review and paste. It describes a **planned** study: the tests have not been run. Nothing has been submitted.
- **Deadline:** abstract **15 January 2027** on https://ecaade.org/conf27/papers/openconf.php
- **Earlier versions:** `research_documents/notes/ecaade_2027_draft_v1.md` (the authors' draft, a shortened version of the CDRF abstract) and `notes/ecaade_2027_draft_v2.md` (two conditions, superseded).
- **Related:** `research_documents/conversation_cdrf_2027.md` (CDRF 2027 abstract, same visual membrane study).

### To do before submitting
- [ ] Check the sand-adhesion sentence (section 4 of the abstract) against what happened at demoulding
- [ ] Keep only the measurements you can take every cycle (section 6 below)
- [ ] When pasting: remove the Topics line, headings and `---`; select the two topics in the form
- [ ] Check that the 300-word count holds in the form (it is exactly 300; citations may count)
- [ ] Optional: email ecaade2027@aalto.fi and digitalfutures@tongji.edu.cn to confirm the overlap with CDRF is acceptable
- [ ] Keep the new cycle data out of the CDRF full paper (due 15 March 2027)

## 2. The call

| Item | Detail |
|---|---|
| Conference | 45th eCAADe, "Symbiotic Ecologies - Designing Across Species, Data, and Time", Aalto University, Espoo, 25-27 August 2027 (workshops 23-24 August) |
| Theme, key phrases | Architecture "shares agency with organisms, sensors, and long futures"; "Could a material remember…"; "experiments that learn, fail, repair, and report back"; "methods that can be read, questioned, and revised by more than us" |
| Abstract | **300 words + references**; completely anonymous (no names, affiliations, acknowledgements, **project names**); non-compliant abstracts disqualified; double-blind |
| Dates | Abstract 15 Jan 2027, feedback 15 Feb, full paper 1 Apr, notification 15 May, camera-ready 15 Jun |
| Topics | 12 areas; the form says "select the area(s) most applicable", no maximum stated |
| Pages read | https://ecaade2027.aalto.fi/ , /dates , /about , /welcome ; https://ecaade.org/conf27/papers/openconf.php and its submit form |

## 3. Originality and overlap with CDRF

eCAADe 2027 publishes no originality rule. What was found:

| Source | Text |
|---|---|
| CDRF 2027 call (https://easychair.org/cfp/CDRF2027 , https://www.digitalfutures.world/) | "Submissions must be original and must not be under consideration by another journal or conference. Plagiarism, including self-plagiarism, is strictly prohibited." Published by Springer, indexed in CumInCAD |
| eCAADe 2026 full-paper page (https://ecaade2026.eu/full-scientific-papers/) | "Each full paper will be checked against (self-) plagiarism and AI-tools. Please, indicate the use of AI tools…"; 4,000-6,000 words, 6-10 pages, APA style |
| ecaade.org "Permission to Republish" | Open access; republication allowed with citation (about reuse after publication) |
| Springer policy pages | Did not load (error 500 and 404) |
| Contacts | ecaade2027@aalto.fi ; eCAADe secretary nele.demeyere@kuleuven.be ; CDRF digitalfutures@tongji.edu.cn |

**Consequences:** new text only (no CDRF sentences); new data only in the eCAADe paper; do not cite the CDRF work in the abstract (unpublished and identifying), cite it in the third person in the full paper; declare AI-tool use if the 2027 rules match 2026.

## 4. Decisions

| Topic | Decision (authors) |
|---|---|
| Direction | eCAADe is the follow-up study with a different focus, not a shortened CDRF paper |
| Angle | B, "the mould across reuse cycles" (chosen over A, calibration and toolpath compensation, and C, designed membranes) |
| Laser scanner | Not used: integrating it in hardware and software would take too long |
| Conditions | One only: plastic film retained as the casting surface and reused. No bare-sand control, no control cast |
| Why retain the film | When membranes were removed before casting, sand stuck to the panel and release was difficult |
| Textile | Tensioned textile only pushes the film down during forming; removed before casting |
| Cycles | Three, one sandbox (a second may be possible), 48 h curing; first cycle is the reference |
| Film | Transparent, so no photogrammetry of the bed |
| Topics | Material Computation, Circularity and Bio-Integrated Design; Robotics, Computational Fabrication and Automated Construction. Computational Design Theory left out so the review stays simple |

## 5. Text (version 3, 300 words)

**Title:** The Mould as Record: Reusing a Forming Film Across Robotic Sand Casting Cycles

```
Sand is widely proposed as a reusable formwork material for freeform concrete, yet its reuse is usually evidenced by finished casts rather than followed across cycles. Robotic sand forming has shown reusability by casting several panels from re-packed sand (Cook et al. 2025), and resin-bonded moulds have been recycled with a measured loss of strength, with stretch fabric laid on the finished mould for release (Li et al. 2023). To our knowledge, a membrane that both shapes a robotic sand mould and serves as its reused casting surface has not been examined.

This paper asks what the membrane and sand bed retain, lose and accumulate over repeated forming, casting and resetting.

In each of three cycles, an identical robotic stamping sequence presses a tensioned textile onto a loose, transparent plastic film over oil-bound sand. The textile is then removed; the film remains as the casting surface. Panels are demoulded after 48 hours, the bed is reset and the same film is relaid in a fixed orientation; the first cycle serves as reference. Each cycle records photogrammetry of the panel, bed depths through the film at fixed points, sand mass added to the bed and adhering to the panel, film mass, distortion of a grid marked on the film, tears, and photographs under fixed lighting scored against a fixed rubric.

Preliminary tests produced a stable mould and a cast panel from a single membrane-assisted stamping sequence, but with membranes removed before casting, sand adhered to the panel and made release difficult.

The full paper will report how panel geometry, surface texture, sand loss and film condition change from cycle to cycle, including where the film fails. Its contribution is a cycle-by-cycle record of the mould as an artefact with a history, and a protocol for testing reuse claims in robotic formwork.

Cook, K., Çapunaman, Ö. B., & Gürsoy, B. (2025). Robotic sand packing for reusable casting formworks: Integrating vision-based toolpath feedback for geometric accuracy. In Proceedings of eCAADe 43 (Vol. 1, pp. 813–822). https://doi.org/10.52842/conf.ecaade.2025.1.813
Li, W., Lin, X., & Xie, Y. M. (2023). A sustainable formwork system based on ice pattern and sand mould for fabricating customised concrete components. Rapid Prototyping Journal, 29(3), 639–654. https://doi.org/10.1108/RPJ-06-2022-0173
```

**How it was written:** present tense for aim and method, future for results, past only for the preliminary tests. No predicted results; the contribution holds whatever the outcome, including failure. No "sustainable", "zero-waste", "novel" or "first". Checked: no five-word phrase shared with the CDRF texts.

## 6. Experiment plan behind the text

**Each cycle (about 3 days):** reset and level the bed; lay the film (fixed orientation, aligned to marks on the sandbox); tension the textile over it; run the same robot program (about 30 min); remove the textile; cast onto the film; demould after 48 h; record; relay the same film without smoothing it.

| Record | How |
|---|---|
| Panel geometry | Phone photogrammetry with scale bars or targets on the frame; compare with the design and the previous panel in Rhino |
| Bed depth | Depth gauge from a straightedge across the frame, 15-20 fixed indentation centres, through the film |
| Sand loss | Mass of sand added to restore the bed; mass of sand stuck to the panel |
| Film | Mass (scale reading 0.1 g or better); grid marked before cycle 1, measure distortion and creases; count tears and holes; photos in fixed positions |
| Surface | Photos under fixed raking light, scored against a fixed rubric by two people separately |
| Process | Existing run logs and `data/log/fabrics/fabric_runs.csv`, one row per cycle |

**Risks to note per cycle:** film tearing or shifting under the pour; concrete pushing the film into hollows; bleed water pooling on the film; reviewers questioning reuse of plastic (answer with the number of cycles a film survives).

**Timeline:** three cycles take about 10 days with one sandbox. Can start after the 15 February feedback and still meet 1 April.

## 7. Literature checked for the gap

| Paper | Finding (full text, `research_documents/references/`) |
|---|---|
| Cook et al. 2025 | Reuse shown by "four adjacent… panels cast from separate instances of robotically packed Kinetic Sand formworks"; no cycle-by-cycle tracking; no membrane; scans guide toolpath changes made by a person |
| Li et al. 2023 | Recycled resin-bonded sand about 15 % weaker at 100 % used sand; stretch fabric used only as a release layer on a finished mould; membrane reuse not discussed |

The gap ("to our knowledge") is a membrane that both forms the mould and stays as its reused casting surface. Scherer 2019 was dropped from this abstract.

## 8. Corrections to Claude's own advice

| Wrong | Right |
|---|---|
| First review found an empty file | It had not been saved yet |
| First suggested revision kept CDRF sentences | Both conferences check self-plagiarism; v3 is new text |
| Wrote that membranes in sand casting are "single-use release layers" | Not supported by the sources; replaced with what Li et al. actually did |
| Proposed photogrammetry of the bed | Not workable with a transparent film; panel photogrammetry and depths through the film instead |
| Suggested Data/Sensing topics (angle A) | Not relevant to the chosen angle B |
| Suggested Computational Design Theory as a possible third topic | Left out by the authors to keep the review simple |

## 9. For the full paper (1 April 2027)

- Follow the 2027 full-paper guidelines when published (2026: 4,000-6,000 words, 6-10 pages, APA, AI-tool declaration).
- Cite the CDRF paper in the third person if it has been accepted.
- Possible theory reading if the framing grows (not checked for this paper): Menges (2012) *Material Computation*, AD 82(2); Oxman (2010) *Material-based Design Computation*; Ingold (2010) "The textility of making".
