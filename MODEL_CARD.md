# QanoonArena G16 model card

**Assigned variant:** A2, QLoRA SFT followed by DPO. The exported SFT log ends at step 464 and epoch 2. The A1 adapter was saved in Colab. The saved DPO training record confirms 232 completed updates and accompanies the final A2 policy in the local handoff ZIP.

## Completed SFT adapter

| Item | Recorded value |
| --- | --- |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Group / seed | G16 / 13 |
| Colab adapter directory | `adapters/a1` |
| Drive backup | `/content/drive/MyDrive/qanoonarena/G16_SFT_20261129_131729_UTC/adapter` |
| Shareable URL / adapter hash | Unavailable in the supplied evidence |
| Training data | 1,851 examples from the provided training split |
| Leakage check | Passed according to the training handoff |
| Epochs / completed optimizer updates | 2 / 464 |
| Training time | 224.4049857656161 minutes, about 3.74 hours elapsed |
| Overall average training loss | `0.20033724194970623` |
| Last displayed interval loss | `0.14383020401000976` |

The two losses measure training. Evaluation accuracy requires a separate evaluation. The fixed SFT configuration specifies LoRA rank 16, alpha 32, dropout 0.05, learning rate `0.0002`, and a 2,048-token sequence cap. The executed setup used 14 warmup steps and the other compatibility changes documented in [DEVIATIONS.md](DEVIATIONS.md#sft-compatibility-changes).

## Completed DPO and A2 policy

The handoff reports 1,851 starter-generated preference pairs, with 1,664 citation pairs and 187 abstention pairs. Leakage checks passed, and the chosen/rejected comparison found zero identical JSON answers. Rejected answers use the starter random wrong-citation or unsupported-answer construction. An earlier TRL activation-offloading attempt stopped at zero updates after reference scoring. A separate PyTorch `save_on_cpu` diagnostic completed one update. The final run disabled TRL activation offloading and used `torch.autograd.graph.save_on_cpu(pin_memory=False)`. [Historical failures and completed workaround](DEVIATIONS.md#failed-memory-workarounds)

| Item | Recorded value |
| --- | --- |
| Completed optimizer updates | 232 |
| Training time / mean training loss | 361.1 minutes / 0.01178771 |
| Local policy | `adapters/a2/` |
| Policy weights SHA-256 | `802d887f5e33dc7dd659b94ef3c62694fc0f2cde7b378e9a42017580e4278103` |
| Drive backup | `/content/drive/MyDrive/qanoonarena/G16_DPO_full_20261129_210715_UTC/adapter` |
| Shareable adapter URL | Pending |

The historical recovery fingerprint is `d0dd00a6e0453956`. The completed record points to that recovery path and lists `a85f9668e2a3c3ce`. The discrepancy and dataset identity remain unresolved. [Recovery evidence](COLAB_STATUS.md#recovery)

## Development results

These A0 development scores were validated locally.

| Variant | Seed 13 | Seed 42 | Seed 2026 |
| --- | ---: | ---: | ---: |
| M0+A0 | 53.85 | 55.88 | 56.20 |
| R1 M1+A0 | 58.65 | 62.16 | 58.59 |

The frozen original M1+A0 scores were 55.12, 59.29, and 56.39 for seeds 13, 42, and 2026, respectively. The manual failure cases apply to that original version. [Original M1 audit](M1_AUDIT.md)

These exported Colab A2 dev runs were validated against their manifests, predictions, score rows and traces.

| Variant | Seed 13 | Seed 42 | Seed 2026 |
| --- | ---: | ---: | --- |
| M0+A2 | 47.13 | 45.72 | 46.62 |
| R1 M1+A2 | 48.14 | 47.44 | 49.12 |


Both A2 arms scored below the corresponding A0 arm and had more ungrounded-citation blocks on dev. The A0/A2 hardware and software environments differ. The valid A2 secret artifacts cover all three M0 seeds and R1 M1 seed 13. R1 M1 seed 42 is partial and seed 2026 lacks final artifacts. Secret correctness is unavailable.

The private package preserves training/training_record.json, training/dpo_training_record.json and the original training/sft_loss.png. The figure report/training_loss.png plots the observed logged loss values. Colab T4 was reported in the handoff. The run records identify packages and measured costs but lack a device log for every stage. Colab's adapter manifest hash 35c72ed4773d is reproduced by hashing the six local adapter files in POSIX case-sensitive path order. Windows path sorting produces 6e44ff25aade from the same six files. An adapter URL still requires the owner to supply the link and grant instructor access.


### Observed A2 mistake

In dev seed 13, DEV-T1-0004 turn 1 emitted the ungrounded ID PPP-263 in both A2 configurations. The monitor cleared the citations and abstained, and the scored reference expected an answer. Trace prefixes are ffed653850 for M0+A2 and 3f1d0730dc for R1 M1+A2.
