# SaigonBite RAD — Team F4

Requirements Analysis and Design project for SaigonBite. The six selected Sprint 1 use cases are UC03 Place an Order and UC04 Track an Order (Mai Bảo Khang, 524H0016), UC07 Confirm or Reject an Incoming Order and UC10 Deliver an Order (Lê Đỗ Minh Thành, 524H0030), and UC13 Manage Hubs and Kitchen Capacity and UC16 Produce Management Reports (Võ Tấn Tài, 524H0126).

## Sprint 1 documents

- [Team report DOCX](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Report.docx) and [PDF](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Report.pdf).
- [Team Workbook](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Workbook.xlsx), [verification checklist](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Final_Checklist.md), and [handover](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Handover.md).
- Editable use-case models and PNGs are in `docs/sprint1/UC03_PlaceOrder`, `UC04_TrackOrder`, `UC07_ConfirmRejectOrder`, `UC10_DeliverOrder`, `UC13_ManageHubs`, and `UC16_ManagementReports`. Shared business-process and domain models are in `docs/sprint1/shared`. A submission copy of 100 model files is in `submissions/sprint1/TeamF4_Final_Submission/models`.
- Individual handoffs: [Khang](docs/sprint1/shared/khang/README.md) and [Tài](docs/sprint1/tai/README.md). Thành's use-case and shared process sources are in the paths above.

The Sprint 1 package is an integration draft. The [checklist](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Final_Checklist.md) records unresolved report and Sprint Log gaps, UC13/UC14 ownership, and conflicting Order status vocabulary. PowerPoint is handled separately by another team member and is not included in this repository package.

## Sprint 2 status

The [Part 3 report draft](submissions/sprint2/TeamF4_SaigonBite_Part3_Report.pdf), [editable DOCX](submissions/sprint2/TeamF4_SaigonBite_Part3_Report.docx), [updated workbook copy](submissions/sprint2/TeamF4_SaigonBite_Part3_Workbook.xlsx), [Part 3 presentation](submissions/sprint2/TeamF4_SaigonBite_Part3_Presentation.pptx), [model source archive](submissions/sprint2/TeamF4_SaigonBite_ModelSources.zip) and [submission checklist](submissions/sprint2/TeamF4_Part3_Submission_Checklist.md) are in `submissions/sprint2`. The presentation was reconstructed from the supplied Part 2 PDF because its editable PPTX was unavailable; it has 17 main slides and 18 unchanged visual-reference slides in an appendix. Sections IV–V and the presentation explicitly mark missing implementation, executed tests, deployment and demonstration. Actual Sprint Log meeting data was not supplied. The [handover](submissions/sprint2/README_Submission.txt) lists the remaining actions; this package is not a complete Part 3 submission.

## Model rendering

Install Java and PlantUML. From the repository root, run `java -jar plantuml.jar -checkonly docs/sprint1/UC13_ManageHubs/diagrams/13-activity.puml` to check syntax, or replace `-checkonly` with `-tpng` to regenerate a PNG. Open `.drawio` files in diagrams.net. The committed PNGs can be viewed without rendering tools.
