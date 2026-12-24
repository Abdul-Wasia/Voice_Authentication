# Voice Authentication

I built this app for my seventh-semester Signals & Systems lab to see how much background noise can change a voice match. If I enroll in a quiet room, what happens when I try to sign in somewhere louder?

The app runs locally in Streamlit. You enter your user ID and password, then record a short sample. The app compares it with the voice profile saved for that ID.

[Read the lab report (PDF)](docs/Voice-Authentication-Report.pdf) · [Run the app](#run-the-app) · [Noise experiment](#noise-experiment)

<img src="docs/sign-in.png" alt="Voice Auth sign-in screen with user ID and password fields and a Continue to voice button" width="640">

## Run the app

I used Python 3.11 on Windows. Open PowerShell in the folder containing [app.py](app.py) and run these commands the first time.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open the address printed in the terminal, usually [localhost:8501](http://localhost:8501). On later runs, just use `python app.py`. The launcher picks up the local virtual environment.

**Use the microphone on the computer running Streamlit.** If you open the page on a phone, the recorder still listens to the computer's microphone.

1. Select **Create account**, enter your name and choose a password.
2. Save the user ID shown on the next screen. Record four to six samples in a quiet room and finish creating the account.
3. Select **Sign in**, enter your ID and password, then record a fresh sample. Keep roughly the same distance from the microphone as you did during enrollment.

## Noise experiment

To isolate the effect of noise, I used the same three-second synthetic signal in every trial. I added progressively louder noise, processed each recording and compared its MFCC features with the clean reference.

| Input signal-to-noise ratio | Cosine similarity | Meets the default 0.80 cutoff? |
| --- | ---: | :---: |
| Clean reference | 1.0000 | Yes |
| 30 dB | 0.9987 | Yes |
| 20 dB | 0.9895 | Yes |
| 10 dB | 0.7749 | No |
| 0 dB | −0.1568 | No |

The **10 dB** trial was the interesting one. It passed the recording quality check, yet its similarity fell below the login cutoff. The quality check estimates noise from how evenly power spreads across frequencies. The comparison measures how closely the processed features resemble the reference. A recording can pass one check and fail the other.

You can reproduce the table without a microphone.

```powershell
.\.venv\Scripts\python.exe -m scripts.noise_probe
```

The [experiment script](scripts/noise_probe.py) uses a fixed random seed. These results describe one generated signal. Measuring how often the app accepts the wrong person or rejects the right one would require labeled recordings from multiple speakers.

## How the voice check works

The [preprocessor](audio/preprocessing.py) converts audio to mono, resamples it when needed and trims silence. By default, it looks for at least one second of detected speech and an estimated signal-to-noise ratio of 5 dB or higher. It then scales the waveform before noise reduction.

The [MFCC extractor](models/feature_extraction.py) calculates 20 mel-frequency cepstral coefficients per frame. Taking the mean and standard deviation of each coefficient gives 40 numbers for the whole clip. The app can compare these vectors using cosine similarity or a support vector machine.

The [login code](authentication/login.py) prefers a compatible Resemblyzer or ECAPA-TDNN speaker embedding when available. ECAPA-TDNN may need to download model weights on first use. Login also reuses the noise-reduction setting saved at enrollment. Use **Re-enroll Voice** to rebuild an older profile with the current setting.

## Administrator setup

There is no default admin account. Open a second PowerShell window in the project folder and follow the prompts.

```powershell
.\.venv\Scripts\python.exe scripts\create_admin.py
```

- **Dashboard** lets you change the minimum match score. The default is 80%. A saved change applies to every user and model on the next voice check.
- **Models & Performance** lets you choose an available model for new accounts and export login summaries as CSV. The success rate tells you how many attempts passed. The logs alone cannot tell you who actually spoke.

The app uses SQLite by default. Set `VOICE_AUTH_DB` to choose another database path. For unattended admin setup, the [setup script](scripts/create_admin.py) reads `VOICE_AUTH_ADMIN_ID` and `VOICE_AUTH_ADMIN_PASSWORD`.

## Tests and limitations

Run the [test suite](tests/) from the project root.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

The tests cover audio processing, model behavior, account registration, login and storage. The app has no liveness check, so a replayed recording could pass the voice step. Keep its use to lab demonstrations.

---

**Signals & Systems Laboratory** · B.E. Computer Science & Engineering, Semester VII<br>
Course instructor — Sir Engr. Asif Ali
