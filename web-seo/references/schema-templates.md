# แม่แบบ Structured Data (JSON-LD)

Structured data คือข้อมูลที่เขียนให้เครื่องอ่าน บอก Google ตรง ๆ ว่าหน้านี้คือร้าน สินค้า หรือบทความ ช่วยให้ Google เข้าใจหน้าแม่นขึ้น และบางชนิดทำให้ผลค้นหาแสดงข้อมูลเพิ่ม (ดาว ราคา เวลาเปิด)

**สารบัญ**
- กฎที่ต้องถือ
- LocalBusiness — ธุรกิจมีหน้าร้านหรือพื้นที่ให้บริการ
- Organization — แบรนด์/บริษัทออนไลน์
- WebSite — ชื่อเว็บ
- BreadcrumbList — เส้นทางหน้า
- Product — หน้าสินค้า
- Article / BlogPosting — บทความ
- FAQPage — คำถามที่พบบ่อย
- รวมหลายชนิดในหน้าเดียว
- สร้างจาก PHP อย่างปลอดภัย
- ตรวจหลังใส่

## กฎที่ต้องถือ

- **ข้อมูลต้องตรงกับที่คนเห็นในหน้า** ราคาใน schema ต้องเท่ากับราคาที่แสดง รีวิวต้องเป็นรีวิวที่อยู่ในหน้านั้นจริง ข้อมูลที่ไม่ตรงหรือแต่งขึ้นเข้าข่ายสแปม Google ถอนสิทธิ์แสดงผลพิเศษของทั้งเว็บได้
- **ไม่ใส่คะแนนรีวิวที่ไม่มีจริง** `aggregateRating` ใช้ได้เมื่อมีรีวิวจากลูกค้าจริงแสดงอยู่ในหน้าเท่านั้น
- **ใช้ URL เต็ม** ทุกช่องที่เป็นลิงก์หรือรูป ขึ้นต้นด้วย `https://`
- **ใส่เฉพาะชนิดที่ตรงกับหน้า** หน้าแรกของร้าน: LocalBusiness + WebSite · หน้าสินค้า: Product + BreadcrumbList · บทความ: Article + BreadcrumbList
- **ช่องไหนไม่มีข้อมูลจริง ให้ลบทั้งบรรทัด** ไม่เว้นค่าว่างและไม่เดา
- รายการชนิดที่ Google แสดงผลพิเศษให้เปลี่ยนอยู่เรื่อย ๆ ก่อนบอกผู้ใช้ว่า "จะได้ดาวในผลค้นหา" ให้เช็กกับเอกสาร Google Search Central หรือเครื่องมือ Rich Results Test และอย่ารับปากว่าจะได้แน่นอน เพราะ Google เป็นฝ่ายตัดสินใจ

วางในหน้าด้วยแท็กนี้ (ใน `<head>` หรือท้าย `<body>` ก็ได้):

```html
<script type="application/ld+json">
{ ... }
</script>
```

## LocalBusiness — ธุรกิจมีหน้าร้านหรือพื้นที่ให้บริการ

ใช้ชนิดที่เจาะจงที่สุดแทน `LocalBusiness` ถ้ามี เช่น `ClothingStore` `Restaurant` `CafeOrCoffeeShop` `BeautySalon` `Dentist` `AutoRepair` `Store` `ProfessionalService`

```json
{
  "@context": "https://schema.org",
  "@type": "ClothingStore",
  "@id": "https://example.com/#business",
  "name": "ชื่อร้านตามป้ายจริง",
  "description": "ประโยคเดียวว่าร้านทำอะไร",
  "url": "https://example.com/",
  "image": ["https://example.com/assets/images/shop-front.jpg"],
  "logo": "https://example.com/assets/images/logo.png",
  "telephone": "+66-80-000-0000",
  "priceRange": "฿฿",
  "address": {
    "@type": "PostalAddress",
    "streetAddress": "เลขที่ ถนน แขวง/ตำบล",
    "addressLocality": "เขต/อำเภอ",
    "addressRegion": "จังหวัด",
    "postalCode": "00000",
    "addressCountry": "TH"
  },
  "geo": { "@type": "GeoCoordinates", "latitude": 0.0, "longitude": 0.0 },
  "openingHoursSpecification": [
    {
      "@type": "OpeningHoursSpecification",
      "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
      "opens": "09:00",
      "closes": "18:00"
    }
  ],
  "sameAs": [
    "https://www.facebook.com/yourpage",
    "https://www.tiktok.com/@yourshop"
  ]
}
```

- ชื่อ ที่อยู่ เบอร์โทร ต้องเขียน**เหมือนกันทุกตัวอักษร**กับใน Google Business Profile และท้ายเว็บ
- เบอร์โทรเขียนแบบสากล `+66` แล้วตัดเลข 0 ตัวหน้า
- พิกัดเอาจาก Google Maps (คลิกขวาที่หมุดร้าน)
- ชื่อวันเป็นภาษาอังกฤษตามที่ schema.org กำหนด

## Organization — แบรนด์/บริษัทออนไลน์ที่ไม่มีหน้าร้าน

```json
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "@id": "https://example.com/#organization",
  "name": "ชื่อแบรนด์",
  "url": "https://example.com/",
  "logo": "https://example.com/assets/images/logo.png",
  "contactPoint": {
    "@type": "ContactPoint",
    "telephone": "+66-80-000-0000",
    "contactType": "customer service",
    "availableLanguage": ["Thai"]
  },
  "sameAs": ["https://www.facebook.com/yourpage"]
}
```

## WebSite — ชื่อเว็บ (ใส่ที่หน้าแรกหน้าเดียว)

```json
{
  "@context": "https://schema.org",
  "@type": "WebSite",
  "@id": "https://example.com/#website",
  "name": "ชื่อเว็บที่อยากให้ขึ้นในผลค้นหา",
  "url": "https://example.com/"
}
```

## BreadcrumbList — เส้นทางหน้า

ต้องตรงกับแถบนำทาง (หน้าแรก › หมวด › หน้านี้) ที่แสดงในหน้า

```json
{
  "@context": "https://schema.org",
  "@type": "BreadcrumbList",
  "itemListElement": [
    { "@type": "ListItem", "position": 1, "name": "หน้าแรก", "item": "https://example.com/" },
    { "@type": "ListItem", "position": 2, "name": "ชื่อหมวด", "item": "https://example.com/category" },
    { "@type": "ListItem", "position": 3, "name": "ชื่อหน้านี้" }
  ]
}
```

## Product — หน้าสินค้า

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "ชื่อสินค้า",
  "description": "คำอธิบายสินค้า",
  "image": ["https://example.com/assets/images/product-1.jpg"],
  "sku": "รหัสสินค้า",
  "brand": { "@type": "Brand", "name": "ชื่อแบรนด์" },
  "offers": {
    "@type": "Offer",
    "url": "https://example.com/product/slug",
    "priceCurrency": "THB",
    "price": "000.00",
    "availability": "https://schema.org/InStock",
    "itemCondition": "https://schema.org/NewCondition"
  }
}
```

- `availability` เลือกตามจริง: `InStock` `OutOfStock` `PreOrder`
- สินค้ามือสอง: `itemCondition` เป็น `https://schema.org/UsedCondition`
- สินค้าที่ราคาเป็นช่วง ใช้ `AggregateOffer` กับ `lowPrice` / `highPrice`
- มีรีวิวจริงในหน้า จึงเพิ่มได้:

```json
"aggregateRating": { "@type": "AggregateRating", "ratingValue": "0.0", "reviewCount": "0" }
```

## Article / BlogPosting — บทความ

```json
{
  "@context": "https://schema.org",
  "@type": "BlogPosting",
  "headline": "หัวข้อบทความ (ตรงกับ h1)",
  "image": ["https://example.com/assets/images/article-cover.jpg"],
  "datePublished": "2026-01-31T09:00:00+07:00",
  "dateModified": "2026-01-31T09:00:00+07:00",
  "author": { "@type": "Person", "name": "ชื่อผู้เขียน", "url": "https://example.com/about" },
  "publisher": {
    "@type": "Organization",
    "name": "ชื่อเว็บ",
    "logo": { "@type": "ImageObject", "url": "https://example.com/assets/images/logo.png" }
  },
  "mainEntityOfPage": "https://example.com/blog/slug"
}
```

- วันที่ใส่เขตเวลาไทย `+07:00` และ `dateModified` เปลี่ยนเฉพาะเมื่อแก้เนื้อหาจริง
- ผู้เขียนควรเป็นคนหรือองค์กรจริงที่มีหน้าแนะนำตัว

## FAQPage — คำถามที่พบบ่อย

```json
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "คำถามตามที่เขียนในหน้า",
      "acceptedAnswer": { "@type": "Answer", "text": "คำตอบตามที่เขียนในหน้า" }
    }
  ]
}
```

ตั้งแต่ปี 2023 Google จำกัดการแสดงกล่องคำถาม–คำตอบในผลค้นหาไว้ที่เว็บราชการและเว็บสุขภาพที่น่าเชื่อถือ (และนโยบายนี้อาจเปลี่ยนอีก) เว็บธุรกิจทั่วไปใส่ได้ ไม่มีโทษ และช่วยให้เครื่องเข้าใจเนื้อหา แต่อย่าบอกผู้ใช้ว่าจะได้กล่อง FAQ ในผลค้นหา ทุกคำถามและคำตอบต้องมองเห็นได้ในหน้า

## รวมหลายชนิดในหน้าเดียว

ใส่หลายแท็ก `<script>` แยกกัน หรือรวมใน `@graph` แล้วเชื่อมกันด้วย `@id`:

```json
{
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "ClothingStore", "@id": "https://example.com/#business", "name": "ชื่อร้าน", "url": "https://example.com/" },
    { "@type": "WebSite", "@id": "https://example.com/#website", "name": "ชื่อร้าน", "url": "https://example.com/",
      "publisher": { "@id": "https://example.com/#business" } }
  ]
}
```

## สร้างจาก PHP อย่างปลอดภัย

สร้างเป็น array แล้วให้ `json_encode` จัดรูปแบบ อย่าต่อสตริง JSON เอง เพราะชื่อสินค้าที่มีเครื่องหมายคำพูดจะทำให้ JSON พังทั้งก้อน

```php
<?php
$schema = [
    '@context' => 'https://schema.org',
    '@type'    => 'Product',
    'name'     => $product['name'],
    'image'    => [$product['image_url']],
    'offers'   => [
        '@type'         => 'Offer',
        'priceCurrency' => 'THB',
        'price'         => number_format((float) $product['price'], 2, '.', ''),
        'availability'  => $product['stock'] > 0 ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
    ],
];
?>
<script type="application/ld+json">
<?= json_encode($schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG) ?>
</script>
```

`JSON_HEX_TAG` กันไม่ให้ข้อความที่มี `</script>` ปิดแท็กก่อนเวลา

## ตรวจหลังใส่

1. รัน `scripts/seo_check.py` — จับ JSON ที่เขียนผิดรูปแบบและรายงานชนิดที่พบ
2. เว็บที่ออนไลน์แล้ว: ทดสอบที่ Rich Results Test (`search.google.com/test/rich-results`) ดูว่า Google อ่านได้และเข้าเกณฑ์ผลพิเศษชนิดใด
3. ตรวจโครงสร้างตาม schema.org ที่ `validator.schema.org`
4. หลังเปิดเว็บ ดูรายงาน Enhancements ใน Google Search Console
