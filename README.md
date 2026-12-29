# 🌐 LinkLock - Real-Time Phishing Website Detection

![LinkLock Banner](https://raw.githubusercontent.com/visxnu/LinkLock/main/LINKLOOCK.png)


🚀 **LinkLock** is a powerful Chrome extension that detects phishing websites in real-time using machine learning. It reads the text of a link, warns about signs of a scam and shows the reasons. It has a web page and a Flask API.

🌍 **Live Demo:** [LinkLock on Render](https://linklock.onrender.com)

## ✨ Features
- ✅ **Real-time phishing detection**
- 🧠 **Machine learning-powered predictions**
- 🔍 **URL feature extraction and analysis**
- 🛡️ **Integrated Flask API for model inference**
- 🌍 **User-friendly Chrome extension**

## 🏗️ Project Architecture
```mermaid
graph TD;
    User-->Chrome_Extension;
    Chrome_Extension-->Flask_API;
    Flask_API-->ML_Model;
    ML_Model-->Prediction;
```

## 📦 Installation & Usage
### 1️⃣ Clone the Repository
```bash
git clone https://github.com/visxnu/LinkLock.git
cd LinkLock
```

### 2️⃣ Backend Setup (Flask API)
```bash
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:10000/`

### 3️⃣ Chrome Extension Setup
1. Open Chrome and navigate to `chrome://extensions/`
2. Enable **Developer Mode**
3. Click **Load Unpacked** and select the `chrome-extension` folder
4. The extension will be added to your browser

## 🚀 Usage
1. Enter a URL in the extension
2. Click "Check"
3. See whether it was flagged. A link that is not flagged can still be a scam.

## 📊 Machine Learning Model
The model reads only the text of a link. It never opens the link, and it ignores `https` and `www`, because many scam sites use https too.

It was trained on about 330,000 real links, with about 60,000 more used to set the threshold. It was then tested on links from sites it had never seen:

| Test links | Number | Result |
|---|---|---|
| Scam links confirmed by JPCERT/CC, Jan to Sep 2026 | 16,177 | **82% caught** |
| Scam links from the OpenPhish feed, Dec 2026 | 125 | **66% caught** |
| Normal pages linked from GitHub "awesome" lists | 6,409 | 2.4% flagged by mistake |
| Normal website homepages | 26,255 | 1.8% flagged by mistake |

**Limits:** it misses about 1 in 5 to 1 in 3 scam links, so "not flagged" does not mean safe. About 40 well-known sites (such as paypal.com), and UAE government sites, are never flagged by the model. The web page also shows separate warning checks, such as a copied brand name.

**What changed:** the first version scored 97% on its own dataset. On 1,500 of the 2026 JPCERT/CC links it caught only 8%, because it relied mostly on whether a link had `https`. (That test ran without its live page lookups.)

- **Model:** gradient boosted trees on 33 link features, combined with logistic regression on short pieces of the link text (scikit-learn)
- **Threshold:** set on separate validation links to allow 2% false alarms
- **Data:** [JPCERT/CC phishurl-list](https://github.com/JPCERTCC/phishurl-list), PhiUSIIL, [PDD](https://github.com/ebubekirbbr/pdd), [OpenPhish](https://github.com/openphish/public_feed) and links from [awesome](https://github.com/sindresorhus/awesome) lists
- **Reproduce it:** [`training/prepare_data.py`](training/prepare_data.py), then [`training/train.py`](training/train.py). Results are in [`training/results.json`](training/results.json).
- The notebook in `dataset/` is the first version.

## 🛠️ Technologies Used
- **Frontend:** JavaScript, HTML, CSS (Chrome Extension)
- **Backend:** Python, Flask
- **Machine Learning:** Scikit-learn, Pandas, NumPy

## 🔥 Screenshots
![Extension UI](https://raw.githubusercontent.com/visxnu/LinkLock/main/screenshots/extension.png)
![Flask API](https://raw.githubusercontent.com/visxnu/LinkLock/main/screenshots/faskapi.png)


## 📝 Future Improvements
- 📈 Test on more everyday links and lower the number of missed scams
- 📊 Add a Power BI dashboard for phishing analytics

## 🤝 Contributing
Contributions are welcome! Feel free to fork, submit issues, or create pull requests.

## 📜 License
This project is licensed under the MIT License.

## ✨ Connect with Me
🔗 [GitHub](https://github.com/visxnu) | 🔗 [LinkedIn](https://www.linkedin.com/in/visxu/) | 📧 Email: vishnuu1690@gmail.com

