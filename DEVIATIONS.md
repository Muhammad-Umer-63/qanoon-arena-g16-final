# DEVIATIONS.md — Group G16

The historical Colab handoff records SFT, DPO setup, and recovery attempts. The saved DPO record in the local handoff ZIP confirms completion of the final run. Numerical equivalence across compatibility changes remains unverified. [Colab status and evidence](COLAB_STATUS.md)

## SFT compatibility changes

| Date | Colab change | Reason | Which results it can affect |
| --- | --- | --- | --- |
| 2026-11-29 | Added `prepare_model_for_kbit_training`. | Prepare the quantized base model for adapter training. | SFT and any subsequent DPO initialized from its adapter. |
| 2026-11-29 | Explicitly cast trainable adapter parameters to `float32` after trainer creation. | Keep trainable parameters in float32 for the mixed-precision training path. | SFT and any downstream run using its adapter. |
| 2026-11-29 | Replaced the ignored `warmup_ratio=0.03` with `warmup_steps=14` for the 464-update run. | The installed trainer ignored the ratio. Fourteen is 3% of 464 rounded to a whole update. | SFT learning-rate schedule and any downstream run using its adapter. |
| 2026-11-29 | Called `set_seed(SEED)` before model loading and adapter creation. | Apply the configured seed before adapter initialization. | SFT initialization and any downstream run using its adapter. |

## DPO compatibility choices used in Colab

| Change | Purpose and effect |
| --- | --- |
| Prepared the quantized base before loading the trainable SFT adapter. | Set up the quantized model for adapter training. |
| Constructed `DPOConfig` directly. | Surface unsupported fields explicitly. |
| Passed a loaded `PeftModel` with `ref_model=None` to TRL 0.29.1. | TRL created a frozen `ref` copy of the starting SFT adapter in this setup. The version-specific reference behavior is documented in the starter notebook comment. |
| Cast trainable policy parameters and reference adapter tensors to `float32` after trainer construction, and kept the reference frozen. | Align dtypes before reference scoring. |
| Replaced the removed `max_prompt_length` argument with explicit token preprocessing. | Cap the prompt at 1,792 tokens and the total sequence at 2,048. Use `keep_end` and reduce prompt allowance further when needed to preserve the full chosen and rejected responses. The recorded run shortened 744 prompts. Suffix truncation can discard earlier instructions and evidence. |
| Enabled reference-score precomputation at batch size 1. | Disabled precomputation during trainer construction and called `_precompute_ref_logps` explicitly after dtype correction and prompt trimming. This reference-scoring phase completed. |

## Failed memory workarounds

The first DPO attempt exhausted T4 VRAM. A retry encountered retained GPU allocations, which a session restart cleared. The corrected run completed reference scoring in 107.22506635983785 minutes. The attempted `activation_offloading=True` mitigation then failed in `activation_offloading.py` at `unpack_tensor_with_streams` → `torch.as_strided` with a storage-out-of-bounds exception. A CPU-memory warning preceded it. The root cause remains unresolved.

## Recovery and completed workaround

The supplied recovery record reports `global_step=0`, `epoch=0`, and empty `log_history` for the failed run. The recovery contains the scored reference dataset and `default` and `ref` adapter snapshots, with trainer state and arguments. It lacks a complete optimizer checkpoint. [Recovery inventory](COLAB_STATUS.md#recovery)

The user reported one successful optimizer update in a separate PyTorch `save_on_cpu` diagnostic, with loss `0.692483`, a changed adapter probe, finite parameters, and peak allocated VRAM of 10.54 GiB.

The completed run used `torch.autograd.graph.save_on_cpu(pin_memory=False)` with TRL activation offloading disabled and precomputed reference scores enabled. The saved record shows **232 completed optimizer updates** on 1,851 pairs, 361.1 minutes of training, mean training loss of 0.01178771, and 10.79 GiB peak allocated GPU memory. The run saved Drive checkpoints every 25 updates and retained two. [Completed DPO record and settings](COLAB_STATUS.md#dpo-settings-and-outcome)

The historical recovery reports fingerprint `d0dd00a6e0453956`. The completed record points to that recovery path and lists `a85f9668e2a3c3ce`. The reason for the mismatch and the identity of the two datasets remain unresolved. [Recovery evidence](COLAB_STATUS.md#recovery)


## Final evaluation and packaging

A0 dev used the local Windows RTX 5060 Laptop GPU stack. A2 dev used Colab. Timing across those environments cannot establish a hardware-controlled speed comparison. The archived T4 training description is reported, while the exported SFT and DPO logs confirm 464 and 232 completed updates. Trainer time was 224.4 and 361.1 minutes, with 107.2 minutes of separately logged reference scoring.

R1 changed the M1 rewrite prompt and canonicalization of verified wrapped IDs. The original M1 runs remain separate. The fixed harness, graph, backend, corpus, configuration and M0 are unchanged from the starter. Separate export roots were used only to route artifacts.

The Windows M0+A0 secret seed-13 queue recorded exit 1 after losing the child exit code. The original code is unknown and independent validation passed on its archived outputs. Two incomplete Colab secret snapshots remain supplemental. Full completion and artifact coverage are documented in the private submission checklist.
