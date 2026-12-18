# نشر bahith.bassamailab.xyz

الطريقة نفسها المتبعة في كلاكيت ودليل العشاء: nginx على الخادم، وشهادة certbot، وصفحة ثابتة.

## قبل أول نشر

أضف في Namecheap سجلاً من نوع **A**: المضيف `bahith`، والقيمة `161.97.99.78`.

## الإعداد لأول مرة (على الخادم، بعد دمج `site/` في `main`)

```bash
dig +short bahith.bassamailab.xyz    # المتوقع: 161.97.99.78
cd /root
curl -fL -o bahith.tar.gz https://github.com/AQBassam/phd-research-kit/archive/refs/heads/main.tar.gz
tar -xzf bahith.tar.gz && cd phd-research-kit-main/site
cp deploy/nginx/bahith-security-headers.conf /etc/nginx/snippets/
cp deploy/nginx/bahith.bassamailab.xyz.conf /etc/nginx/sites-available/bahith.bassamailab.xyz
ln -s /etc/nginx/sites-available/bahith.bassamailab.xyz /etc/nginx/sites-enabled/
bash deploy/install.sh
bash deploy/verify.sh http://127.0.0.1 bahith.bassamailab.xyz
certbot --nginx -d bahith.bassamailab.xyz --redirect
bash deploy/verify.sh
```

## من 1.9.0: الموقع يُبنى ولا يُنسخ من المستودع

صار الموقع يُبنى بـ `python tools/build_site.py`، فيضيف إلى `site/` الدليلَ (`/guide/`) وسجلَّ الإصدارات (`/changelog/`) و`version.json` و`llms.txt` و`llms-full.txt`. والناتج ملف واحد `bahith-site-vX.Y.Z.tar.gz` يرفقه سير العمل `release` بكل إصدار. لذلك يرفض `install.sh` التشغيل من `site/` في المستودع مباشرة.

**مرة واحدة قبل أول نشر بهذه الطريقة:** الدليل يحتاج سياسة أمان (CSP) تسمح بملف `guide.js`. أضف إلى الملف الحي `/etc/nginx/sites-available/bahith.bassamailab.xyz` كتلة `location /guide/` كما هي في `deploy/nginx/bahith.bassamailab.xyz.conf` (فوق سطر `location ~ /\.`)، وفي **كتلتي** 80 و443 إن كان certbot قد فصلهما. لا تنسخ الملف كله فوق الحي، لأن certbot عدّله. وأضف `application/javascript text/plain` إلى `gzip_types` (اختياري). يتولى `install.sh` نسخ ملف الرؤوس الجديد `bahith-guide-headers.conf`، وينبّهك إن لم يجد الكتلة، ويتحقق `verify.sh` من سياسة الدليل.

## تحديث لاحق (يدوياً)

```bash
cd /root
curl -fL -o site.tar.gz https://github.com/AQBassam/phd-research-kit/releases/latest/download/bahith-site-v1.10.1.tar.gz   # اسم آخر إصدار
tar -xzf site.tar.gz && cd bahith-site-v1.10.1
bash deploy/install.sh && bash deploy/verify.sh
```

التراجع: `bash deploy/rollback.sh`.

## النشر الآلي مع كل إصدار (اختياري)

سير العمل `release` ينشر الموقع بنفسه بعد بناء الإصدار، فقط إن فعّلته. يحتاج إلى:

| أين في GitHub | الاسم | القيمة |
|---|---|---|
| Settings → Secrets and variables → Actions → Variables | `BAHITH_DEPLOY` | `true` (بغيرها لا ينشر) |
| Settings → Secrets and variables → Actions → Secrets | `BAHITH_SSH_HOST` | عنوان الخادم |
| | `BAHITH_SSH_USER` | مستخدم للنشر |
| | `BAHITH_SSH_KEY` | مفتاح SSH خاص بالنشر وحده (بلا كلمة مرور) |
| | `BAHITH_SSH_KNOWN_HOSTS` | ناتج `ssh-keyscan -t ed25519 <الخادم>` بعد التحقق من بصمته |
| Settings → Environments | `production` | اختياري: اجعل النشر ينتظر موافقتك (Required reviewers) |

على الخادم: أنشئ مستخدماً للنشر، وضع المفتاح العام في `~/.ssh/authorized_keys`، واسمح له بتشغيل سكربت التثبيت وحده دون كلمة مرور، مثلاً في `/etc/sudoers.d/bahith-deploy`:

```
deploy ALL=(root) NOPASSWD: /usr/bin/bash /tmp/bahith-site-v*/deploy/install.sh
```

(السطر أضيق ما يمكن مع مسار ثابت؛ إن أردت أضيق منه فانقل التثبيت إلى مجلد يملكه root.)

## عند كل إصدار للحزمة

1. **Actions → prepare release → Run workflow** برقم الإصدار الجديد: يكتبه في `plugin.json` وكل نسخه، ويؤرخ قسم «Unreleased» في `CHANGELOG.md`، ويفتح طلب دمج. أو محلياً: `python tools/version.py set X.Y.Z`.
2. راجع ملاحظات الإصدار في طلب الدمج وادمجه.
3. انشر Release بوسم `vX.Y.Z`. يتحقق سير العمل `release` من اتفاق الرقم في كل مكان (ويتوقف إن اختلف)، ويبني الملفات ويرفقها، وينشر الموقع إن كان النشر مفعّلاً.

ما زال يدوياً في `index.html`: عدد الاختبارات ونتيجة التوجيه، ولقطة الدليل في `assets/`. أما رقم الإصدار وروابط التنزيل فلم تعد تحتاج تعديلاً: الرقم يتزامن، والروابط تشير إلى آخر إصدار دائماً.
