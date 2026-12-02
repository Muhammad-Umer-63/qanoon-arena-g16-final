# G16 source package

Use a new repository for any public distribution. The original origin already tracks restricted course corpus/data and starter smoke predictions. This source-only package excludes those files, contributions, secret material, results, weights and logs. The course workflow is stored under scripts/ so copying the package into a new repository does not activate a job that requires the withheld data.

For instructor-authorized reproduction, supply the original course corpus and data privately in the expected harness paths, create the Python environment from requirements, and obtain the A2 policy separately from its owner. Use the fixed harness and seeds listed in the README. The original notebook is the starter; g16_training_procedure.ipynb preserves the selected training source from the executed Colab notebook. It includes diagnostic and recovery cells and needs manual setup. No new model runs were performed during packaging.

## Instructor-provided reproduction inputs

- Obtain the original course corpus for harness/corpus and the authorized train, dev, smoke and leakage-check inputs for harness/data. Obtain the secret questions separately if the instructor authorizes secret evaluation.
- Obtain Qwen/Qwen3-4B-Instruct-2507 through the model provider and the verified six-file A2 adapter through the private course submission. Set the notebook clone URL and Drive paths for your authorized workspace.
- The source-only unit tests use fixtures. Reproducing scores, traces, and the smoke-regression gate requires the private inputs. The accepted smoke baseline, official results, and trace bundles are separate from this repository.
