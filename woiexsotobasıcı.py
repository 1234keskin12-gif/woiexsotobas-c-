from flask import Flask, render_template_string, request
import smtplib, time, requests, json
from email.mime.text import MIMEText

app = Flask(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Woiexs Oto Basıcı</title>
    <style>
        body {margin:0;padding:0;background:#000;color:#0ff;font-family:Segoe UI, sans-serif;
              overflow-x:hidden;overflow-y:auto;}
        canvas {position:fixed;top:0;left:0;width:100%;height:100%;z-index:-1;}
        .container{max-width:960px;margin:30px auto;background:rgba(0,0,0,0.72);
                   padding:22px;border-radius:14px;}
        h1{text-align:center;color:#0ff;text-shadow:0 0 10px #39f;margin-top:0;}
        label{display:block;margin-top:10px;color:#0ff;}
        input,textarea{width:100%;padding:8px;margin-top:4px;border-radius:8px;border:none;
                       background:#061018;color:#bff;}
        textarea{resize:vertical;min-height:100px;}
        button{background:#0ff;border:none;padding:10px 18px;border-radius:8px;margin-top:12px;cursor:pointer;
            box-shadow:0 0 10px #0ff;font-weight:600;}
        button:hover{background:#39f;color:#fff;}
        .grid{display:grid;grid-template-columns:1fr 1fr;gap:20px;}
        .card{background:rgba(0,0,0,0.55);padding:16px;border-radius:12px;}
        .success{color:#58ff58;}
        .fail{color:#ff7a7a;}
        ul{list-style:circle;padding-left:20px;}
        a.button-link{display:inline-block;margin-top:10px;padding:8px 14px;background:#39f;color:#fff;
            border-radius:8px;text-decoration:none;box-shadow:0 0 6px #39f;}
        a.button-link:hover{background:#0ff;color:#000;}
        pre{background:#0a0f14;color:#bff;padding:12px;border-radius:10px;overflow-x:auto;}
        small.muted{color:#6fd;opacity:.75}
    </style>
</head>
<body>
  <canvas id="stars"></canvas>
  <script>
    const canvas=document.getElementById("stars");
    const ctx=canvas.getContext("2d");
    let stars=[];
    function resize(){canvas.width=window.innerWidth;canvas.height=window.innerHeight;}
    window.addEventListener('resize',resize); resize();
    const COUNT = 500;
    for(let i=0;i<COUNT;i++){
      stars.push({x:Math.random()*canvas.width,y:Math.random()*canvas.height,r:Math.random()*1.6+0.2,s:Math.random()*0.4+0.15});
    }
    function animate(){
      ctx.clearRect(0,0,canvas.width,canvas.height);
      ctx.fillStyle="#0ff";
      for(const s of stars){
        ctx.globalAlpha = 0.6 + 0.4*Math.sin((s.y+s.x)/200);
        ctx.beginPath();
        ctx.arc(s.x,s.y,s.r,0,2*Math.PI);
        ctx.fill();
        ctx.globalAlpha = 1;
        s.y+=s.s; if(s.y>canvas.height) { s.y=0; s.x=Math.random()*canvas.width; }
      }
      requestAnimationFrame(animate);
    }
    animate();
    function toggleSent(){
      const box=document.getElementById('sentMails');
      box.style.display = (box.style.display==='none' || box.style.display==='') ? 'block' : 'none';
    }
    function toggleSpam(){
      const box=document.getElementById('spamReport');
      box.style.display = (box.style.display==='none' || box.style.display==='') ? 'block' : 'none';
    }
  </script>

  <div class="container">
    <h1>Woiexs Oto Basıcı</h1>
    <div class="grid">
      <div class="card">
        <h3>Normal Gönderim</h3>
        <form method="post" action="/">
          <label>Gönderen Mail:</label><input type="email" name="sender_email" required>
          <label>Uygulama Şifresi:</label><input type="password" name="sender_password" required>
          <label>Konu:</label><input type="text" name="subject" required>
          <label>Alıcı Mailler (her satırda bir tane):</label><textarea name="recipient_emails" required></textarea>
          <label>HTML İçerik:</label><textarea name="html_templates" required></textarea>
          <label>Gönderim Aralığı (sn):</label><input type="number" name="interval" value="5" min="1">
          <button type="submit">Gönder</button>
        </form>
      </div>

      <div class="card">
        <h3>Spam Test</h3>
        <p class="muted">Test adresi almak için:<br>
          <a href="https://www.mail-tester.com" target="_blank">Mail‑Tester</a>, 
          <a href="https://www.glockapps.com/email-spam-tester/" target="_blank">GlockApps</a>, 
          <a href="https://mailgenius.com/" target="_blank">MailGenius</a>,
          <a href="https://www.experte.com/spam-checker" target="_blank">Experte</a>
        </p>
        <form method="post" action="/spamtest_send">
          <label>Gönderen Mail:</label><input type="email" name="sender_email" required>
          <label>Uygulama Şifresi:</label><input type="password" name="sender_password" required>
          <label>Konu:</label><input type="text" name="subject" required>
          <label>Spam Test Adresi:</label><input type="text" name="mailtester_email" required>
          <label>HTML İçerik:</label><textarea name="html" required></textarea>
          <button type="submit">Spam Test Et</button>
        </form>
        <small class="muted">Not: Spam skoru Postmark SpamCheck API ile içerikten hesaplanır; Mail‑Tester skoru için linke tıklayın.</small>
      </div>
    </div>

    {% if results %}
      <button type="button" onclick="toggleSent()">Gönderilen Mailleri Göster</button>
      <div id="sentMails" style="display:none;margin-top:15px;">
        <h3>Gönderilen Mailler</h3>
        <ul>
          {% for row in results %}
            {% if row.status == 'success' %}
              <li>{{ row.email }} - Gönderildi</li>
            {% else %}
              <li>{{ row.email }} - Hata ({{ row.info }})</li>
            {% endif %}
          {% endfor %}
        </ul>
      </div>
    {% endif %}

    {% if spam_report %}
      <button type="button" onclick="toggleSpam()">Spam Skoru Göster / Gizle</button>
      <div id="spamReport" style="display:none;margin-top:15px;">
        <h3>Spam Skoru (Postmark SpamCheck)</h3>
        <pre>{{ spam_report }}</pre>
      </div>
    {% endif %}

    {% if spam_link %}
      <h3>Mail‑Tester Sonucu</h3>
      <a href="{{ spam_link }}" target="_blank" class="button-link">Skoru Aç</a>
    {% endif %}
  </div>
</body>
</html>
"""

@app.route('/', methods=['GET','POST'])
def index():
    results = []
    spam_link = None
    if request.method == 'POST':
        s_email = request.form['sender_email']
        s_pass = request.form['sender_password']
        subj = request.form['subject']
        recipients = [e.strip() for e in request.form['recipient_emails'].splitlines() if e.strip()]
        html_content = request.form['html_templates']
        interval = int(request.form.get('interval', '5'))

        try:
            with smtplib.SMTP_SSL('smtp.gmail.com',465) as server:
                server.login(s_email, s_pass)
                for email_addr in recipients:
                    try:
                        msg = MIMEText(html_content, 'html')
                        msg['Subject'] = subj
                        msg['From'] = s_email
                        msg['To'] = email_addr
                        server.send_message(msg)
                        results.append({'email': email_addr, 'status': 'success', 'info': 'Gönderildi'})
                    except Exception as e:
                        results.append({'email': email_addr, 'status': 'fail', 'info': str(e)})
                    time.sleep(interval)
        except Exception as e:
            results.append({'email': 'SMTP', 'status': 'fail', 'info': 'Bağlantı hatası: ' + str(e)})

    return render_template_string(HTML_TEMPLATE, results=results, spam_report=None, spam_link=spam_link)

@app.route('/spamtest_send', methods=['POST'])
def spamtest_send():
    results = []
    s_email = request.form['sender_email']
    s_pass = request.form['sender_password']
    subj = request.form['subject']
    mailtester_email = request.form['mailtester_email']
    html_content = request.form['html']
    spam_link = None
    spam_report_text = None

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com',465) as server:
            server.login(s_email, s_pass)
            msg = MIMEText(html_content, 'html')
            msg['Subject'] = subj
            msg['From'] = s_email
            msg['To'] = mailtester_email
            server.send_message(msg)
            results.append({'email': mailtester_email, 'status': 'success', 'info': 'Mail gönderildi'})
            if "mail-tester.com" in mailtester_email:
                localpart = mailtester_email.split("@")[0]
                spam_link = f"https://www.mail-tester.com/{localpart}"
    except Exception as e:
        results.append({'email': mailtester_email, 'status': 'fail', 'info': str(e)})

    try:
        r = requests.post("https://spamcheck.postmarkapp.com/filter",
                          json={"email": html_content, "options":"long"}, timeout=15)
        if r.status_code == 200:
            data = r.json()
            spam_report_text = json.dumps(data, ensure_ascii=False, indent=2)
        else:
            spam_report_text = json.dumps({"error":"API erişim hatası","status":r.status_code}, ensure_ascii=False, indent=2)
    except Exception as e:
        spam_report_text = json.dumps({"error": str(e)}, ensure_ascii=False, indent=2)

    return render_template_string(HTML_TEMPLATE, results=results, spam_report=spam_report_text, spam_link=spam_link)

if __name__ == '__main__':
    app.run(debug=True)
