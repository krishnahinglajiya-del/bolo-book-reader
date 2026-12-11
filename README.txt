BOLO BOOK READER - Windows and Mac app
=====================================
Reads PDF, Word (.docx) and text books aloud in Indian English voices
(Microsoft Azure voices, plus computer voices). Click anywhere on a page to start there.
with expression and natural pauses. Word files keep their original design.

-------------------------------------------------------------
STEP 1 - Install Node.js (one time only)
-------------------------------------------------------------
Download the "LTS" version from https://nodejs.org and install it.

-------------------------------------------------------------
STEP 2 - Build the app
-------------------------------------------------------------
WINDOWS: double-click  BUILD-WINDOWS.bat
         You get, in the "dist" folder:
           Bolo-Book-Reader-Setup-1.2.0.exe     -> installer (Start menu + desktop icon)
           Bolo-Book-Reader-1.2.0.msi           -> MSI installer (for offices / IT)
           Bolo-Book-Reader-Portable-1.2.0.exe  -> runs without installing
         Only want the MSI? double-click  BUILD-WINDOWS-MSI.bat

MAC:     First time only, open Terminal in this folder and run:
             chmod +x BUILD-MAC.command
         Then double-click  BUILD-MAC.command
         You get "Bolo-Book-Reader-1.2.0-Mac.dmg" in the "dist" folder
         (works on Intel and Apple M1/M2/M3/M4 Macs).

Note: .exe and .msi are Windows-only and must be built on Windows.
Mac does not use MSI - the Mac installer is the .dmg, built on a Mac.

-------------------------------------------------------------
NO MAC? BUILD BOTH FOR FREE ON GITHUB
-------------------------------------------------------------
1. Make a free account at github.com and create a new repository.
2. Upload ALL files of this folder (including the hidden .github folder).
3. Open the "Actions" tab. The build starts by itself (about 10 minutes).
4. Click the finished run -> download "Bolo-Windows" and "Bolo-macOS".

-------------------------------------------------------------
FIRST TIME OPENING
-------------------------------------------------------------
Windows: if "Windows protected your PC" appears, click
         "More info" -> "Run anyway". (The app is not code-signed.)
Mac:     right-click the app -> Open -> Open.
         (Only needed the first time, because the app is not signed by Apple.)

-------------------------------------------------------------
OFFLINE VOICES (optional, for use without internet)
-------------------------------------------------------------
For reading without internet, add Indian voices to your computer:

Windows 10/11:
  Settings -> Time & language -> Speech -> Manage voices -> Add voices
  -> "English (India)"  (gives Heera and Ravi). Restart the app.

Mac:
  System Settings -> Accessibility -> Spoken Content -> System voice
  -> Manage Voices -> English (India) -> download Rishi, Veena / Isha.
  Restart the app.

-------------------------------------------------------------
MICROSOFT AZURE VOICES (official, free tier)
-------------------------------------------------------------
5 natural Indian voices: Neerja, Prabhat, Neerja Expressive, Swara, Madhur.
Neerja Expressive also speaks with real emotion (cheerful / sad).
Free for 500,000 characters (5 lakh) a month - about one book a month.

One-time setup (about 10 minutes):
 1. Go to portal.azure.com and create a free Microsoft Azure account.
 2. Search "Speech service" -> Create.
      Region: Central India    Pricing tier: Free F0
 3. Open the new resource -> "Keys and Endpoint" -> copy KEY 1.
 4. In Bolo, click a Microsoft Azure voice card, paste the key,
    choose Central India, press "Save and test".
Your key is saved only on your own computer.

Without a key (or without internet) Bolo uses your computer's own voices.
Tip: Bolo Book Reader.html opened in the Microsoft Edge browser also
gives free Neerja and Prabhat voices without any key.

-------------------------------------------------------------
MP3 AUDIOBOOK
-------------------------------------------------------------
To save a whole book as MP3 (with the natural Microsoft Neerja / Prabhat
voices), use tools/pdf_to_audiobook.py - instructions are at the top of that file.

-------------------------------------------------------------
TRY WITHOUT BUILDING
-------------------------------------------------------------
Open this folder in a terminal and run:   npm install   then   npm start
