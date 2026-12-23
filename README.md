# مُفسِّر — البحث في تفاسير القرآن (CS418)

الميسر والسعدي وابن كثير، وثيقة لكل آية.
المصدر: github.com/spa5k/tafsir_api ونص القرآن من github.com/fawazahmed0/quran-api

## التشغيل

    python app.py            # http://127.0.0.1:5000

لا يحتاج إلى أي مكتبات. لا تفتح `index.html` مباشرة من الجهاز، فالمتصفح يمنع تحميل الفهرس بهذه الطريقة.

## The 10 project steps

| Step | Where |
|---|---|
| 1. Gather documents (100+ pages) | `crawl.py` -> `documents.json`; HTML crawling with BeautifulSoup: `crawl_shamela.py` |
| 2. Preprocess | `engine.py`: `normalize_arabic`, `Preprocessor` |
| 3. Inverted index | `engine.py`: `_build_index`; view it with `export_index.py` |
| 4. TF-IDF vectors | `engine.py`: `_build_doc_vectors` |
| 5. Process the query | `engine.py`: `search` |
| 6. Similarity | `engine.py`: cosine in `search`, BM25 in `search_bm25` (bonus) |
| 7. Rank | `engine.py`: the sort at the end of `search` |
| 8. Top X results | the website; `search.py` in the terminal |
| 9. Evaluate | `evaluate.py` + `qrels.json` |
| 10. Optimize | `evaluate.py` compares 8 settings |

The website runs the same formulas in JavaScript (`public/app.js`) on the index built by `build_index.py`.

    pip install -r requirements.txt
    python crawl.py
    python search.py "بر الوالدين" 5
    python export_index.py
    python evaluate.py
    npm run zip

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
