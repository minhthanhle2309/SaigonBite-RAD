# SaigonBite RAD — Team F4

Requirements Analysis and Design project for SaigonBite. The six selected Sprint 1 use cases are UC03 Place an Order and UC04 Track an Order (Mai Bảo Khang, 524H0016), UC07 Confirm or Reject an Incoming Order and UC10 Deliver an Order (Lê Đỗ Minh Thành, 524H0030), and UC13 Manage Hubs and Kitchen Capacity and UC16 Produce Management Reports (Võ Tấn Tài, 524H0126).

## Sprint 1 documents

- [Team report DOCX](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Report.docx) and [PDF](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Report.pdf).
- [Team Workbook](submissions/sprint1/TeamF4_Final_Submission/TeamF4_SaigonBite_Sprint1_Workbook.xlsx), [verification checklist](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Final_Checklist.md), and [handover](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Handover.md).
- Editable use-case models and PNGs are in `docs/sprint1/UC03_PlaceOrder`, `UC04_TrackOrder`, `UC07_ConfirmRejectOrder`, `UC10_DeliverOrder`, `UC13_ManageHubs`, and `UC16_ManagementReports`. Shared business-process and domain models are in `docs/sprint1/shared`. A submission copy of 100 model files is in `submissions/sprint1/TeamF4_Final_Submission/models`.
- Individual handoffs: [Khang](docs/sprint1/shared/khang/README.md) and [Tài](docs/sprint1/tai/README.md). Thành's use-case and shared process sources are in the paths above.

The Sprint 1 package is an integration draft. The [checklist](submissions/sprint1/TeamF4_Final_Submission/TeamF4_Sprint1_Final_Checklist.md) records unresolved report and Sprint Log gaps, UC13/UC14 ownership, and conflicting Order status vocabulary. PowerPoint is handled separately by another team member and is not included in this repository package.

## Sprint 2 status

No `docs/sprint2` or `submissions/sprint2` deliverables were present on the fetched team branches at integration time. Sections IV–V of the Sprint 1 report are labelled for Sprint 2; they are not completed implementation or test evidence. Before Part 3 submission, the team must add reviewed Sections IV–V, an updated Sprint Log, model source files, and the other required files from the official Final Project Requirements.

## Model rendering

Install Java and PlantUML. From the repository root, run `java -jar plantuml.jar -checkonly docs/sprint1/UC13_ManageHubs/diagrams/13-activity.puml` to check syntax, or replace `-checkonly` with `-tpng` to regenerate a PNG. Open `.drawio` files in diagrams.net. The committed PNGs can be viewed without rendering tools.
