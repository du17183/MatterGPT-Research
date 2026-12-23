# Chapter 3 evidence map for the frozen C2 method

C2 applies a finite-state constraint during MatterGPT generation. The state comprises a header or atom phase, the current node count and coverage mask, and the current edge endpoint state. The mask makes each chosen index address a previously emitted node, rejects slots that cannot finish coverage within the remaining budget, and allows EOS at an eligible terminal boundary. It does not use downstream energy or a best-of-N score to alter model probabilities.

P116 evaluates the frozen policy on 128 distinct reduced compositions and three released MLE checkpoints, with 3,072 requests per decoder. Reasonable CIF yield increases from 2,130/3,072 to 2,765/3,072, a 20.67 percentage-point gain. The paired interval in the frozen report is [16.93, 24.61] percentage points. P410 uses 32 of these targets for system integration. The two experiments are not independent target cohorts. The scientific claim covers the tested generation and reconstruction contract. Property scores are proxy evaluations.

Use the P116 decision and evidence in the archive, P410 Figure 2 and Figure 3, and the archived C2 source tests when drafting Chapter 3. This map is a reading index. Chapters 4 and 5 retain their previously frozen text; the original Chapter 3 manuscript is a separate asset.
