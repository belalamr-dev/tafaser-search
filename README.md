# مُفسِّر — البحث في تفاسير القرآن (CS418)

الميسر والسعدي وابن كثير، وثيقة لكل آية.
المصدر: github.com/spa5k/tafsir_api ونص القرآن من github.com/fawazahmed0/quran-api

## التشغيل

    python app.py            # http://127.0.0.1:5000

لا يحتاج إلى أي مكتبات. لا تفتح `index.html` مباشرة من الجهاز، فالمتصفح يمنع تحميل الفهرس بهذه الطريقة.

## الملفات

- `engine.py`: المعالجة، الفهرس المعكوس، TF-IDF، البحث المنطقي، cosine و BM25
- `build_index.py`: يبني `public/idx` و `qrels.json` وبيانات صفحة التقييم
- `evaluate.py`: مقاييس التقييم
- `public/app.js`: البحث في المتصفح والصفحات (الرئيسية، النتائج، الوثيقة، التقييم)
- `public/fx.js` و `public/wow.js`: الحركات والمؤثرات
- `public/style.css` و `public/wow.css`: التصميم، و `public/rtl.css`: تعديلات العربية

## اختصارات لوحة المفاتيح

`/` للبحث، `J` و `K` للتنقل بين النتائج، `Enter` لفتح النتيجة، `N` و `P` للتنقل بين المطابقات في صفحة الوثيقة.

## إعادة البناء

    mkdir data && cd data && sh ../download.sh && cd ..
    pip install -r requirements.txt
    python build_index.py

## النشر

    npx vercel --prod
