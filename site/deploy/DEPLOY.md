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

## تحديث لاحق

حمّل الأرشيف وفكّه كما سبق، ثم `bash deploy/install.sh` و`bash deploy/verify.sh`. التراجع: `bash deploy/rollback.sh`.

## عند كل إصدار للحزمة

حدّث في `index.html` رقم الإصدار وروابط التنزيل وعدد الاختبارات ونتيجة التوجيه، ورقم `version.json`، ولقطة الدليل في `assets/`.

`site/` لا يدخل ملف الإضافة: أضف `-x "site/*"` إلى أمر `zip` عند بناء `.plugin`.
