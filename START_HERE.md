# Dashboard: saare badlav ek jagah

Ye files latest `main` (PR #10 tak) ke upar extract karni hain. `code\` folder mein koi badlav nahi hai,
isliye report ke numbers wahi rehte hain.

## Lagane ka tareeka
1. Is zip ke `PQC-Final` folder ke andar ka sab kuch apne project folder mein copy karein (replace: haan).
   `.streamlit` hidden folder bhi copy hona chahiye, theme usi mein hai.
2. Project ke root folder se, venv active karke:

       pip install -r requirements.txt -r requirements_dashboard.txt
       streamlit run dashboard\stego_app.py

3. Browser mein http://localhost:8501 kholein.

## Kya kya juda hai
| Page | Kya hota hai |
|---|---|
| Hide | Text ya chhoti file chhupana, keys ka safar (sender side), ML-DSA signature, file downloads |
| Decrypt and measure | Stego audio + `.dk.enc` + passphrase -> message -> parameters -> **Download report (PDF)**; neeche Keys aur Security tests |

Saath mein: light colourful theme, gradient banner, result cards.

## Report
Decrypt karne ke baad parameters ke neeche **Download report (PDF)** hai. Robustness test ke results PDF mein chahiye to
pehle test chalayein, phir download karein. PDF mein message, passphrase ya keys nahi likhe jaate.

## Files
| File | Kaam |
|---|---|
| dashboard\stego_app.py | Screens |
| dashboard\pipeline.py | Project ke `code\facade_real.py` se hide / extract aur time |
| dashboard\metrics.py | PSNR, SSIM, MSE, BER waghera ke formulas |
| dashboard\robustness.py | Attack test (`scripts\e7_robustness.py` ke functions) |
| dashboard\extras.py, extras_ui.py | Signature aur steganalysis |
| dashboard\pdf_report.py | PDF report (project ke matplotlib se) |
| dashboard\style.py, .streamlit\config.toml | Look aur theme |
| tests\test_stego_dashboard.py | Dashboard ke tests |
| run_dashboard.bat, requirements_dashboard.txt | Chalane ke liye |

## Dhyan dein
- PSNR, SSIM, MSE, BER jaise parameters sirf usi file ke aate hain jo isi dashboard se chhupayi gayi ho aur dashboard
  tab se chal raha ho (page refresh chalega, app band karke dobara chalana nahi).
- Decrypt ke liye sirf passphrase kaafi nahi, usi message ki `.dk.enc` file bhi chahiye.
- Resample aur MP3 attacks ke liye `ffmpeg` PATH par hona chahiye.
- QBER BB84 simulation ka hai, audio ka nahi. Imperceptibility ki PSNR / SSIM limits dashboard ke liye chuni gayi hain;
  report mein likhne se pehle team ya sir se confirm karein.
- Testing Linux par hui hai. Windows par abhi check karna baaki hai.

## GitHub par daalna
    git switch main
    git pull
    git switch -c tarun-dashboard
    (files copy karein)
    git add .streamlit dashboard tests\test_stego_dashboard.py run_dashboard.bat requirements_dashboard.txt
    git commit -m "Add live hide/decrypt dashboard"
    git push -u origin tarun-dashboard
Phir GitHub par pull request banayein.
