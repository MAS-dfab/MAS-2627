# CDRF 2027 abstract: conversation record

19-20 December 2026. Written by Claude on request. Paths start from `07_RoboticSandscapes/student_work/group_1/`.

## 1. Start here

- **Status:** the abstract is ready to paste (section 3). It has not been submitted, as far as this record knows.
- **`research_documents/cdrf_2027.md` (saved 20 Dec, 19:11) does not yet hold the corrected text.** It still has the typos and lacks the concrete panel sentence (section 4).
- **Deadline:** 21 December 2026, time zone not stated.

### To do before submitting
- [ ] Copy the text of section 3 into `cdrf_2027.md` and into the submission text box (plain text, no headings or `---`)
- [ ] Enter the title and keywords in their own fields
- [ ] Look for a PDF upload. The call asks for a PDF with 1-3 figures; the text box may only be the registration step
- [ ] If there is no upload: submit the text and ask digitalfutures@tongji.edu.cn where the PDF goes
- [ ] Figure 1: the five 13 December results side by side (plastic, elastic + mesh, none, mesh, elastic + plastic). Figures 2 and 3, optional: where the membrane sits in earlier work and in ours; mould and cast panel
- [ ] Check that the names Çapunaman, Ö.B. and Gürsoy display correctly

## 2. The call

| Item | Detail |
|---|---|
| Conference | DigitalFUTURES CDRF 2027, "Matter Intelligence", The Bartlett, UCL, London, 8-9 July 2027 |
| Abstract | About 600 words including title, 3-5 keywords, 1-3 figures and key references; PDF; English |
| Judged on | Quality, originality, relevance |
| Abstract deadline | 21 December 2026 on EasyChair and the DigitalFUTURES site; Tongji's page still says 15 December |
| Later dates | Acceptance 15 January, full paper (max. 10 pages) 15 March, notification 15 April, revised paper 17 May 2027 |
| Submit | https://easychair.org/conferences/?conf=cdrf2027 |
| Pages read | https://easychair.org/cfp/CDRF2027 and https://caup.tongji.edu.cn/caupen/5f/b7/c33444a417719/page.htm . The UCL page blocked automated access; the user pasted its theme text |

## 3. Text to submit (532 words with references, about 555 with title and keywords)

**Title:** Flexible Intermediary: Membranes as an Active Tool and Material in Robotic Sand Forming

**Keywords:** robotic fabrication, sand formwork, membrane forming, robotic stamping, material behaviour

```
Sand is an established material for reusable moulds in freeform concrete casting. However, loosely bound sand remains prone to crumbling and local collapse when displaced by forming tools, especially along narrow ridges between adjacent impressions. In preliminary hand tests, placing a flexible membrane over the sand bed visibly reduced this crumbling. This study investigates how a membrane can act as both tool and material, transferring the tool's pressure whilst imposing its own mechanical behaviour on the sand.

Existing work in robotic sand forming controls geometry through toolpath and end-effector design, using 3D scanning to guide refinement and repeated passes of the same toolpath to improve compression (Cook et al. 2025). In contrast, membranes have been used as release layers between sand and concrete (Li et al. 2023) or designed to serve as the formwork itself (Scherer 2019). To our knowledge, membranes have not been examined as an intermediate layer between tool and sand during forming, where their elasticity, porosity and texture could influence the shape of the mould.

The research compared off-the-shelf membranes under the same sequence of robotic indentations. A tessellation of triangles, rhombi and hexagons set the position, depth and tilt of each indentation. A collaborative robot pressed this pattern into oil-bound sand using three interchangeable 3D-printed stamping heads. Elastic textile, plastic film and porous mesh were selected for their differing elasticity, porosity and texture, and tested singly and in layers, with bare sand as a control. Textiles were hand-tensioned and clamped to the sandbox, whilst film and mesh were laid loose because, in hand tests, tension tore the film and deformed the mesh openings. Eleven full robotic tests were conducted in three sets, each set using identical robot positions. Membranes were removed after each test, and surfaces were assessed visually for continuity, texture and local collapse.

With robot positions unchanged, each membrane produced a visibly different surface. Bare sand produced clean troughs with brittle ridges, judged unlikely to withstand casting. Tensioned textile left continuous, vault-like surfaces without residual imprint, appearing to compact the sand between indentations. Loose film shifted with each stamp, transferring its creases onto the sand as texture. Loose mesh let grains pass through, leaving a powdery finish and less stable ridges. Layering tensioned textile over loose film combined continuity with crease texture in a single stamping sequence, leaving a stable mould once the membranes were removed. A concrete panel cast from this mould carried over both: a smooth overall form with visible creases. These findings are visual; geometric deviation between digital models and physical artefacts has yet to be measured.

The results suggest that membranes are influential in robotic sand forming, changing surface character without altering the programmed robot positions. Membrane choice therefore becomes a design parameter for sand moulds, alongside the toolpath. Future work will 3D scan the sand before and after forming, compare membrane tests with repeated passes on bare sand, and retain membranes during casting.

Cook, K., Çapunaman, Ö.B., Gürsoy, B. (2025). Robotic Sand Packing for Reusable Casting Formworks. eCAADe 43.
Li, W., Lin, X., Xie, Y.M. (2023). A sustainable formwork system based on ice pattern and sand mould. Rapid Prototyping Journal, 29(3).
Scherer, A.L. (2019). Concrete Form[ing]work. eCAADe 37 / SIGraDi 23.
```

## 4. Changes against the saved file (19:11)

| # | Change | Why |
|---|---|---|
| 1 | Concrete panel sentence put back | Without it nothing shows that the method works for casting |
| 2 | Scan "before and after forming", not only "pre-operation" | A scan before forming records the bed, not the result |
| 3 | "To our knowledge… have not been examined" | "Not extensively examined" suggests that others have done it |
| 4 | "In hand tests" added to the film and mesh sentence | Otherwise it reads as if the robot damaged them |
| 5 | "Sand moulds", not "concrete moulds" | Accuracy |
| 6 | Li et al. 2023 in text and list; "Scherer 2019" without the extra full stop | Consistency |
| 7 | reusable, cast, continuity, comprising, artefacts, "Eleven" | Typos |

## 5. The argument

- **Gap:** robotic sand forming works through toolpath, tool and scanning; membranes release or contain the concrete. A membrane between tool and sand *during forming* was not found.
- **Aim:** compare membranes under the same robot positions.
- **Main finding:** same positions, visibly different surfaces.
- **Meaning:** the membrane is a design parameter alongside the toolpath.

### Facts behind it
| Fact | Source |
|---|---|
| 21 full runs in the sand; 11 of them in three sets with identical programmed positions (0.0 mm difference within a set) | Run logs, compared 19 Dec |
| 11 Dec: mesh, pinned elastic, plastic. 13 Dec: plastic, elastic + mesh, none, mesh, elastic + plastic. 14 Dec afternoon: pinned elastic, plastic, elastic + plastic | `data/log/fabrics/fabric_runs.csv` |
| Film tore and mesh openings deformed under tension in hand tests | User |
| Bare sand gave clean troughs but brittle ridges | User, deck of 18 Dec |
| Final mould: textile over plastic (plastic against the sand), one run, membranes removed before casting | User |
| Cast panel: smooth overall form, plastic creases visible | User |
| Sand: oil sand, written as "oil-bound sand" to avoid confusion with petroleum oil sand | User |

### Not supported, so do not claim
- Faster, more accurate, "novel", "first" or "essential"
- Measured compaction or depth: results are visual only
- Identical conditions: sand levels were not recorded, and the 13 December plastic run pressed more slowly than the other four
- That one pass replaces several: the bare-sand test was also a single run

## 6. Literature

35 papers since 2019 were checked: 18 on sand or earth formwork, 17 on membranes for casting concrete. None was found to press a membrane into sand as a forming tool and compare membranes. Most were read as abstracts only, so this supports "to our knowledge", not "first".

| Paper | Use | Read |
|---|---|---|
| Cook et al. 2025, https://doi.org/10.52842/conf.ecaade.2025.1.813 | Robotic Kinetic Sand forming; 3D scans guide toolpath changes made by a person; three consecutive passes improved compression; no membrane | Full text |
| Li et al. 2023 (online 2022), https://doi.org/10.1108/rpj-06-2022-0173 | Spandex laid on a finished sand mould as a release layer; scanning only checks the concrete; mould formed around ice, not by a robot | Full text searched |
| Scherer 2019, https://doi.org/10.52842/conf.ecaade.2019.2.759 | Tailored and simulated fabric formwork | Full text searched |
| Engholt & Pigram 2019, https://doi.org/10.52842/conf.caadria.2019.1.053 | Fabric stiffened with robotic plastic printing; useful for layering | Full text searched |
| Lim et al. 2020, https://doi.org/10.1016/j.conbuildmat.2019.117075 | Membrane over adjustable rods; concrete printed on it | Abstract |
| Cook et al. 2024, https://doi.org/10.52842/conf.ecaade.2024.1.017 | Surface patterns from toolpath and spring-back | Abstract |
| Nan & Vigorito 2024, https://doi.org/10.1007/978-981-97-0621-1_16 | Concrete printed on robot-shaped sand | Abstract |
| Tessmann & Mehdizadeh 2019, https://doi.org/10.1007/978-3-030-29829-6_37 | Stretched elastic membranes as moulds | Abstract |
| Pašić & Jovanović 2025, https://doi.org/10.24867/31fa20pasic | Fabric simulation matched to prototypes | Abstract |
| Loh et al. 2023, https://doi.org/10.52842/conf.caadria.2023.2.119 | Robot-held knitted formwork, scanned casts | Full text searched |
| Narynov et al. 2026, https://doi.org/10.26577/jpcsit20540726 | Learned prediction for correcting sand-clay moulds, simulation only | Abstract |

**Still to check:** an IAAC studio page reportedly used latex to hold sand in place during casting (https://www.iaacblog.com/programs/robotic-sandcast/). It blocked access.

### What abstracts contain
Of 33 abstracts read: objective and method 100 %, context 64 %, findings 61 %, significance 64 %, research gap 24 %. One person's reading, so approximate. This led to the five parts: context, gap, objective and method, findings, significance.

## 7. Decisions

| Topic | Decision |
|---|---|
| Efficiency and accuracy | Dropped as claims; no measurements or baseline |
| Predicting membrane behaviour, feedback from earlier runs | Not in the question; scanning is future work |
| Structure | Five parts, pasted as continuous paragraphs without headings |
| Citation of repeated passes | Cook et al. 2025, as motivation only |
| Keywords | Stamping chosen over casting because of the limit of five |

## 8. Corrections to Claude's own advice

| Wrong | Right |
|---|---|
| Suggested giving feedback more prominence | Cook et al. 2025 already did scan feedback for sand formwork |
| First outline had nine sections | Reduced to five |
| Then said the outline was wrong because it resembled a short paper | Extended abstracts may resemble one; the faults were fragmentation and detail |
| Said no source existed for repeated forming | Cook et al. 2025 report three passes |
| Said Cook's scans feed back into the toolpath | A person makes the changes from the scans |
| Dropped the main finding from the opening of section 4 | Put back as its first sentence |

## 9. For the full paper (15 March 2027)

Visual evidence alone may be thin for 10 pages. Without the robot:
1. Measure the cast panel: 10-15 depths against the design, or a 3D scan.
2. Score the photos of the 11 runs against fixed criteria, by two people separately.

With the robot: one pass with a membrane against one and three passes on bare sand, scanned before and after; repeat each condition; record the sand level and how the bed was prepared.

**Also check:** the deck's concrete recipe, "5kg Concrete Mix/7L Water", looks wrong, and the textile + plastic caption repeats the mesh text.
