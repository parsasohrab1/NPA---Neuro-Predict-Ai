# Article submission content

Branch `article-submission-content` holds the material for the article planned for this product. The product code on the default branch is unchanged.

| Item | Value |
|------|-------|
| Target venue | Current Medical Imaging – ویژه‌شماره‌ی مدل‌های بنیادی توضیح‌پذیر و دوقلوی دیجیتال |
| Type | special |
| Deadline | 2027-07-16 |
| Official page | https://www.eurekaselect.com/call-for-papers-detail/8207/specialissue/mostRecent |
| Abstract rule (Bentham Science journal) | Single paragraph of up to 250 words, no references; objective, methods, results, conclusion in running text. Typical length 150–250 words; keywords 4–6. |

## Title
Attention-Based Fusion of Brain MRI and Biomarkers for Explainable Neurodegenerative Disease Risk Assessment

## Abstract (draft)
Early assessment of Alzheimer's and Parkinson's disease risk requires combining brain imaging with biomarkers and cognitive tests, but most imaging models use a single modality and give no explanation that a clinician can check. This paper presents an explainable multimodal framework that processes MRI with a convolutional neural network and processes biomarker and cognitive-test data with a multilayer perceptron. An attention-based fusion layer weights the two representations for each patient, and explanation maps and feature attributions are shown to the user together with the risk estimate. The framework is deployed as a web service connected to PACS and hospital information systems through DICOM and HL7/FHIR. We evaluated it on [dataset, N subjects] using subject-level cross-validation. The fused model reached an AUC of [X] for [disease/task], compared with [Y] for the MRI-only model and [Z] for the biomarker-only model. Attention weights showed that [pattern], and explanation maps highlighted [regions] in agreement with [clinical reference]. [N] clinicians rated the explanations as useful in [X]% of cases. These results show that attention-based fusion can improve risk assessment over single-modality models while keeping decisions inspectable.

**Keywords:** explainable AI; multimodal fusion; brain MRI; Alzheimer's disease; Parkinson's disease; attention

## Before submitting
1. Replace every `[bracketed]` placeholder with values measured by the team on real data; no number in the draft is a result.
2. Add author names and affiliations; confirm the abstract limits in the venue's author guidelines (the limits above are typical for the venue family).
3. Add the experiment scripts and data description used for the results to this branch.
4. The Word file for the submission system is prepared in the platform repository (`outputs/abstracts/`).
