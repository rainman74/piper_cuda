# Piper voices

These are unmodified Piper voice models downloaded from
[rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) (and, for
the Hessisch voice, from
[Thorsten-Voice/Hessisch](https://huggingface.co/Thorsten-Voice/Hessisch)).
The `.onnx` model files are stored with Git LFS; the `.onnx.json` configs and
license files are stored directly in Git.

Each voice has its own `.MODEL_CARD` file next to the model. The table below
summarizes the license stated in each model card; the model card and the
linked license text are authoritative.

| Voice | License | Notes |
|---|---|---|
| de_DE-eva_k-x_low | M-AILABS Speech Dataset license (BSD-style) | Attribution required; commercial use permitted; see `MAILABS-LICENSE.txt` |
| de_DE-karlsson-low | M-AILABS Speech Dataset license (BSD-style) | Attribution required; commercial use permitted; see `MAILABS-LICENSE.txt` |
| de_DE-kerstin-low | CC0 | |
| de_DE-kerstin-medium | CC0 | |
| de_DE-mls-medium | CC BY 4.0 | 236 speakers; see `CC-BY-4.0.txt` |
| de_DE-pavoque-low | CC BY-NC-SA 4.0 | **Non-commercial**, share-alike; see `CC-BY-NC-SA-4.0.txt` |
| de_DE-ramona-low | M-AILABS Speech Dataset license (BSD-style) | Attribution required; commercial use permitted; see `MAILABS-LICENSE.txt` |
| de_de-thorsten-hessisch_high | CC0 1.0 | Source: Thorsten-Voice/Hessisch (Oct 2023 model) |
| de_DE-thorsten-high | CC0 | |
| de_DE-thorsten-medium | CC0 | Default inference: noise_scale 0.5, noise_w 0.333 |
| de_DE-thorsten_emotional-medium | CC0 | 8 speakers = emotions (0–7); default inference: noise_scale 0.5, noise_w 0.333 |
| en_GB-alan-low | All rights reserved (Mycroft AI) | Model card: **not licensed for commercial use** |
| en_GB-alan-medium | All rights reserved (Mycroft AI) | Model card: **not licensed for commercial use** |
| en_GB-alba-medium | CC BY 4.0 | See `CC-BY-4.0.txt` |
| en_GB-aru-medium | CC BY 4.0 | 12 speakers; see `CC-BY-4.0.txt` |
| en_GB-cori-high | Public domain | Dataset: LibriVox recordings |
| en_GB-cori-medium | CC BY 4.0 | Hi-Fi Multi-Speaker English TTS Dataset (NVIDIA) |
| en_GB-jenny_dioco-medium | Jenny dataset license | Attribution required ("Jenny"; "Jenny (Dioco)" where practical); commercial use permitted; see `JENNY-LICENSE.txt` |
| en_GB-northern_english_male-medium | CC BY-SA 4.0 | Share-alike; see `CC-BY-SA-4.0.txt` |
| en_GB-semaine-medium | CC BY-NC-SA 4.0 | **Non-commercial**, share-alike; 4 speakers; see `CC-BY-NC-SA-4.0.txt` |
| en_GB-southern_english_female-low | CC BY-SA 4.0 | Share-alike; see `CC-BY-SA-4.0.txt` |
| en_GB-vctk-medium | CC BY 4.0 | 109 speakers; see `CC-BY-4.0.txt` |

License text files in this folder:

- `MAILABS-LICENSE.txt` — license from the M-AILABS Speech Dataset repository
- `JENNY-LICENSE.txt` — attribution terms for the Jenny dataset
- `CC-BY-4.0.txt`, `CC-BY-SA-4.0.txt`, `CC-BY-NC-SA-4.0.txt` — Creative Commons legal code

The voice model cards are copied from the sources above. Model card source URL
for a rhasspy voice: `https://huggingface.co/rhasspy/piper-voices` (path
`<language>/<voice>/<quality>/MODEL_CARD`).
