(() => {
  if (window.__prophunterLoaded) return;
  window.__prophunterLoaded = true;

  const VERSION = "4.19";
  const host = location.hostname;
  const platform = host.includes("facebook.com") ? "facebook" : host.includes("threads.") ? "threads" : host.includes("instagram.com") ? "instagram" : "khac";

  // Đổi thành false nếu bạn chỉ muốn quét bài đăng chính và bỏ qua hoàn toàn bình luận trên Facebook
  const INCLUDE_FB_COMMENTS = true;
  // Quét tập trung 25-30 bài mới nhất đầu nhóm rồi tải lại để không trễ nhịp khách mới
  const MAX_POSTS_PER_CYCLE = 28;
  const MAX_ITEMS_SCANNED_PAGE = 95;

  const fold = (s) => (s || "").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/\s+/g, " ").trim();
  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  const foldKeepLines = (s) => (s || "").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").split(/\r?\n/).map((ln) => ln.replace(/[ \t]+/g, " ").trim()).join("\n");
  const cleanPostText = (s) => (s || "").replace(/\ufffc/g, "").replace(/(?:\s*(?:-\s*\[\s*\][a-zA-Z0-9\s]{0,6})?(?:Ẩn bớt|An bot|See less|Xem thêm|See more)\s*)+$/i, "").trim();

  // Danh sách từ khóa ý định cho BÀI ĐĂNG CHÍNH (tách riêng "ib minh", "xin gia", "tu van can" cho bình luận)
  let PREFILTER = [
    "tim mua", "can mua", "muon mua", "mua nha", "tim nha", "tim dat", "tim chung cu", "tim can", "can tim",
    "can thue", "tim thue", "muon thue", "tim phong", "thue phong", "thue nha", "tim tro", "thue tro",
    "can tro", "can phong", "tim phong tro", "tim studio", "tim 1n1k", "tim 2n1k", "tim ccmn",
    "can thue phong", "muon thue phong", "tim nha thue", "thue chung cu", "tim chung cu mini",
    "tai chinh", "ngan sach", "con can nao", "ai co can", "nao co can",
    "ai co phong", "bac nao co phong", "ai con phong", "con phong nao", "ai co nha", "bac nao co nha", "ai con nha",
    "dang kiem", "kiem nha", "kiem phong", "kiem can", "kiem tro", "nho ae tim", "nho anh chi tim", "nho moi nguoi tim"
  ];
  const POST_IGNORE_PREFILTER = new Set(["ib minh", "xin gia", "tu van can"]);

  // Cụm từ chốt nóng trong bình luận ngắn dưới bài rao bán / cho thuê
  const HOT_COMMENT_PHRASES = [
    "xin gia", "con k", "con ko", "con khong", "con phong", "con can",
    "quan tam", "xin anh", "cho xin anh", "xin dia chi", "dia chi", "gia sao", "gia bn",
    "gia bao nhieu", "bao nhieu", "o dau", "cho nao", "xem phong", "xem nha",
    "nhan minh", "tu van", "gui anh", "gui thong tin", "gui chi tiet",
    "xin tt", "xin thong tin"
  ];
  const HOT_COMMENT_RES = HOT_COMMENT_PHRASES.map((k) => new RegExp(`(?<![a-z0-9])${escRe(k)}(?![a-z0-9])`));

  // Phản hồi của chủ bài / môi giới trả lời khách -> bỏ qua
  const SELLER_REPLY_RE = /(?<![a-z0-9])(?:da ib|da inbox|da nhan|check ib|check tin nhan|check tn|check mess|em ib roi|minh ib roi|ib roi|gui roi|da gui|ban check|b check|check inb|rep ib)(?![a-z0-9])/;

  // ---------------- BỘ LỌC 3 TẦNG (v4.18) ----------------
  // Bài bị nhận diện là tin sale sẽ KHÔNG gửi làm khách, nhưng ĐƯỢC GIỮ NGỮ CẢNH để quét bình luận "ib", "xin giá" bên dưới!
  const SPAM_CLOAK_RE = /-{2,}[a-z]{1,4}-{2,}/;
  const NON_BDS_SERVICE = [
    "dich vu don nha", "van chuyen rac", "don rac gia dinh", "don do cu",
    "chuyen nha tron goi", "chuyen tro gia re", "cho do chuyen tro",
    "rac di nha sach", "hut be phot", "thong tac cong", "ve sinh dieu hoa", "sua dieu hoa"
  ];
  const LISTING_START_RE = /^[\W_]*(?:(?:chinh chu\s+)?(?:can\s+)?(?:ban|(?:cho|ho)\s+(?:nu\s+|nam\s+)?(?:thue|the))(?![a-z0-9])|con phong(?!\s*(?:k\b|ko\b|khong\b|nao\b|\?))|phong trong|can ho dich vu|ccmn moi|ccmn full do|chao ban|chia se(?:\s+them)?\s+danh sach|trong phong|khai truong\b|uu dai dac biet|homestay\b|li xi\b)/;

  const BAIT_STRIP_RES = [
    /(?<!ai )(?<!nao )(?<!can )(?<!nho )\b(?:ho\s+tro|tu\s+van|nhan|chuyen|giup)\s+(?:xem\s+(?:phong|nha)\s*[,/&\-]?\s*)?(?:tim|kiem|thue)\s+(?:cac\s+)?(?:phong|tro|nha|can|ccmn|studio|mat\s+bang|nguyen\s+can)[^\n.!?;]{0,65}/g,
    /\bkhong\s+can\s+tim\s+dau\s+xa\b/g,
    /\btim\s+(?:phong|tro|nha|can)\s+(?:kho|nhanh|thong\s+minh|dung\s+nhu\s+cau|chua\s+bao\s+gio|mien\s+phi)[^\n.!?;]{0,60}/g,
    /\b(?:cho\s+(?:cac\s+)?ban|danh\s+cho|ban\s+nao|cac\s+ban|neu\s+ban\s+dang|(?<!co )anh\s+chi\s+nao|ace|mn|moi\s+nguoi)\b[^\n.!?;]{0,55}\b(?:dang\s+|nghiem\s+tuc\s+|co\s+nhu\s+cau\s+)?(?:muon\s+)?(?:can|tim|thue)\s+(?:phong|tro|nha|can|studio|ccmn)\b/g,
    /\bai\s+co\s+nhu\s+cau\s+(?:thue|tim|mua)\b[^\n.!?;]{0,35}/g,
    /\b(?:can\s+)?tim\s+(?:khach|nguoi)\s+(?:thue|o)\b/g,
    /(?<![a-z0-9])(?:cho|ho)\s+(?:nu\s+|nam\s+|sv\s+|sinh\s+vien\s+|khach\s+)?(?:thue|the)(?![a-z0-9])/g,
    /\b(?:moi\s+khach|nhan)\s+thue\s+(?:phong|nha|can)\b/g,
    /\b(?:voi|theo)\s+ngan\s+sach[^\n.!?;]{0,35}(?:nhu\s+cau|deu\s+co)\b/g,
    /\b(?:pass|nhuong|sang\s+nhuong)\s+(?:lai\s+|gap\s+|nhanh\s+)?(?:phong|tro|can)\b/g,
    /\b(?:can\s+)?tim\s+(?:\d+\s+)?(?:ban|nu|nam|nguoi)\s+(?:o\s+ghep|cung\s+phong|ghep)\b/g
  ];

  const SALE_HARD_PHRASES = [
    "tincity", "10 phut la co phong", "90land", "anh don house", "anhdon house",
    "quet qr", "tham gia nhom de nhan phong", "nhan phong moi moi ngay",
    "khong thu phi nguoi thue", "tim phong nhanh - khong mat phi", "tim phong nhanh khong mat phi",
    "tim phong nhanh - mien phi", "tong hop phong nhieu khu vuc", "danh sach phong",
    "quan ly nha tro", "quan li nha tro", "quan ly tro", "quan li tro",
    "xem phong mien phi", "hoan toan mien phi", "khong mat phi moi gioi", "mien phi moi gioi",
    "full map ha noi", "full map hnoi", "full map hn", "xach vali den o",
    "nguoi that viec that", "dung anh - dung gia", "dung anh dung gia",
    "can tim khach thue", "moi khach thue phong", "dang ho co chu", "minh dang ho",
    "lien he truc tiep voi chu nha", "ban nao co khach tim phong", "tim phong kho",
    "khong can tim dau xa", "thoi diem vang", "san phong gia tot", "lap phong",
    "chot som keo lo", "1000+ phong", "hang loat chu nha", "uu dai ngap tran",
    "uu dai dac biet", "dai giam gia", "li xi thang dau", "ho tro thang dau",
    "0d coc", "khong can coc", "nhieu muc gia khac", "phong o nhieu noi",
    "dap ung cac nhu cau", "nha em co duy nhat", "truc thu nhat", "truc thu hai",
    "tim phong thong minh", "tim phong dung nhu cau", "tim phong chua bao gio",
    "ben minh co cac slot", "homestay", "inbox page", "ib page",
    "hoa hong", "ae day", "anh em day", "chinh chu gui", "ket noi ae",
    "nhan ky gui", "tuyen cong tac vien", "tuyen sale", "chao ban",
    "la lua chon dang tham khao", "inbox em giu lich", "inbox ngay de nhan thong tin",
    "khong nhan nguoi nuoc ngoai", "nhan khach nuoc ngoai", "khong nhan xe dien", "khong xe dien",
    "phi mem", "tham gia ngay nhom", "tham gia nhom zl", "tham gia nhom zalo", "vao nhom zl", "vao nhom zalo"
  ];

  const SALE_BUZZ_PHRASES = [
    "gia chi tu", "gia tot", "gia thue cuc tot", "full do nhu anh", "nhu anh", "nhu hinh",
    "phong moi tinh", "nha moi tinh", "nha moi xay", "toa moi", "toa nha moi",
    "can ho sieu vip", "brand new", "cuc chill", "thiet ke hien dai", "full tien nghi",
    "o to do cua", "oto do cua", "oto tan cua", "bai gui canh nha",
    "pccc", "phong chay chua chay", "bao ve truc 24", "camera an ninh",
    "chinh chu", "phong vao o ngay", "nha vao o ngay", "vao o luon", "o duoc ngay", "o duoc luon",
    "don vao ngay", "nhan phong", "mot so phong co", "nhan pet", "cho nuoi pet",
    "khong han che nguoi o", "nha nay gia chu", "vi tri trung tam", "vi tri thuan tien",
    "thuan tien di lai", "thuan tien di chuyen", "gan cac truong", "gan cac tuyen duong",
    "phong dang san", "phong dang trong", "phong trong", "trong phong", "con phong trong",
    "hien con phong", "trong san", "ben minh co phong", "ben em co phong",
    "phu hop sinh vien va nguoi di lam", "phu hop cho cac ban", "phu hop khach thich",
    "phu hop o nhom", "phu hop o lau dai", "khach thien chi", "cuoi nam gia dang tot",
    "deu co", "gia ca phu hop", "phong nao cung xinh", "chot som",
    "full do", "may giat rieng", "thuan tien cho nguoi di lam", "thuan tien cho sinh vien"
  ];

  const LANDLORD_OFFER_RE = /(?<![a-z0-9])(?:(?:cho|ho)\s+(?:nu\s+|nam\s+|sv\s+|sinh\s+vien\s+|khach\s+)?(?:thue|the)\s+(?:phong|nha|tro|can|chung\s+cu|studio|ccmn|mat\s+bang|chdv|1n1k|2n1k|toa|nguyen\s+can)|chinh\s+chu\s+(?:truc\s+tiep\s+)?(?:cho\s+thue|ban)|(?:can\s+)?ban\s+(?:nha|dat|chung\s+cu|can\s+ho|gap))(?![a-z0-9])/;
  const SEEKER_BEFORE_OFFER_RE = /(?<![a-z0-9])(?:ai\s+co|bac\s+nao\s+co|ai\s+biet|cho\s+nao|nha\s+nao|phong\s+nao|tim\s+cho|tim\s+noi|can\s+tim|dang\s+tim|muon\s+tim)\b/;
  const SELF_INVENTORY_RE = /(?<![a-z0-9])(?:minh|ben\s+minh|em|ben\s+em|nha\s+em|tui)\s+(?:dang\s+|hien\s+)?(?:co|con)\s+(?:duy\s+nhat\s+|kha\s+nhieu\s+|cac\s+)?(?:\d+\s+)?(?:phong|tro|slot|toa|can)(?!\s*(?:k\b|ko\b|khong\b|nao\b|\?))/;
  const EMPTY_OR_OPENING_RE = /(?<![a-z0-9])(?:con\s+trong\s+\d*\s*(?:phong|phoh)?|ben\s+em\s+con\s+trong|phong\s+dep\s+vua\s+trong|thang\s+\d+\s+trong\s+phong|khai\s+truong\s+(?:ccmn|nha|toa|can\s+ho|phong)|con\s+\d+\s+phong(?!\s*(?:k\b|ko\b|khong\b|nao\b|\?)))/;
  const BROKER_SERVICE_RE = /(?<!ai )(?<!nao )(?<!can )(?<!nho )\b(?:ho\s+tro|tu\s+van|nhan|chuyen)\s+(?:xem\s+(?:phong|nha)\s*[,/&\-]?\s*)?(?:tim|kiem)\s+(?:cac\s+)?(?:phong|tro|nha|can|ccmn|studio|mat\s+bang|nguyen\s+can)\b/;
  const AUDIENCE_CALLOUT_RE = /(?<![a-z0-9])(?:cho\s+ban\s+nao|danh\s+cho\s+ban|neu\s+ban\s+dang|cho\s+ai\s+dang|(?<!co )anh\s+chi\s+nao|cac\s+ban\s+sinh\s+vien\s+oi|ai\s+co\s+nhu\s+cau\s+(?:thue|ib)|ace\s+co\s+nhu\s+cau|quan\s+tam\s+ib|qtam\s+ib|ai\s+quan\s+tam\s+ib|mn\s+lien\s+he\s+truc\s+tiep|mn\s+vui\s+long\s+ib)/;
  const SELLER_CTA_RE = /(?<![a-z0-9])(?:ibzalo|inbox\s+(?:ngay|page|em\s+(?:gui|giu|ngay)|minh\s+(?:de|gui|ngay))|ib\s+(?:em|minh)\s+(?:gui|ngay|qua\s+zalo|de\s+lay|de\s+xem|truc\s+tiep)|ib\s+zalo\s+(?:minh|em)|mess\s+cho\s+(?:minh|em)|alo\s+cho\s+chung\s+toi|lien\s+he\s+(?:truc\s+tiep|em|anh|chi|co|chu|nhanh|de\s+(?:duoc\s+)?xem)|vui\s+long\s+(?:lien\s+he|ib)|nhan\s+(?:em|minh)\s+(?:lun|ngay|nha))/;
  const SELLER_CONTACT_LABEL_RE = /(?<![a-z0-9])(?:z[\W_]+a[\W_]+l[\W_]+o|z[\W_]+alo|za[\W_]+lo|z@lo|(?:l\.?\s*h|lien\s+he|goi\s*\/\s*zalo|zalo\s*\/\s*hotline|zalo|zl|hotline|call\s*\/\s*zl)\s*[/:\-.|\s]*(?:em|minh|anh|chi|co|chu|nhanh|zalo|zl|ib\s+truc\s+tiep|[a-z]{2,12}\s*:)?\s*(?:[0o]\d|\d{8})|[0o]\d[\d.\s\-oO]{7,13}\s*(?:\(\s*(?:zalo|zl|call|chinh\s+chu|[a-z]{2,15})|\/\s*(?:mess|zalo|zl)|[:\-–—]\s*[a-z]{2,15})|(?:^|\n)\s*:\s*0\d[\d.\s\-]{7,13})/;
  const EXACT_ADDR_RE = /(?:\b(?:so\s+nha|sn|so)\s+\d+[a-z]?\b|\b(?:dau\s+)?ngo\s+\d+(?:\/\d+)?|\bngach\s+\d+(?:\/\d+)?|(?:^|\n)\s*\d{2,4}[a-z]?\s+(?!nguoi\b|phong\b|tang\b|m2?\b|trieu\b|tr\b|ty\b|ti\b|cu\b|xe\b|thang\b|phut\b|ngay\b|ban\b)[a-z]{2,})/;
  const LISTING_HEADING_RE = /(?:^|\n)\s*[-*•]?\s*(?:dia\s+chi|noi\s+that|vi\s+tri(?:\s+thuan\s+tien)?|luu\s+y|tien\s+ich(?:\s+noi\s+bat)?|dich\s+vu|gia\s+(?:thue|cho\s+thue|phong|chi\s+tu)|dien\s+tich|thiet\s+ke|trang\s+bi\s+san|price|lien\s+he(?:\s*\/\s*zalo)?|zalo(?:\s*\/\s*hotline)?|hotline|lh)\s*:/g;
  const UTILITY_SPEC_RE = /(?:\bdien\s*[:.\s]*\d+(?:[.,]\d+)?\s*(?:k|000)|\bnuoc\s*[:.\s]*\d+(?:[.,]\d+)?\s*(?:k|000)|\bve\s+sinh\s*[:.\s]*\d+\s*k|\bdich\s+vu\s*[:.\s]*\d+\s*k|\b(?:coc\s*1\s*dong\s*1|dong\s*1\s*coc\s*1|thanh\s+toan\s+1\s*coc\s*1)\b)/;
  const MAX_OCCUPANTS_RE = /\btoi\s+da\s+\d+\s*(?:nguoi|xe|ban)\b/;
  const HASHTAG_RE = /(?:^|\s)#[a-z0-9_]{2,}/g;
  const PRICE_TAG_OR_CHAIN_RE = /(?:#\d+(?:[.,]\d+)?tr\d*|#1n1k|#2n1k|\d+tr\d?\s*[-–]\s*\d+tr\d?\s*[-–]\s*\d+tr)/;
  const BULLET_SPEC_LINE_RE = /(?:^|\n)\s*[-*•]\s*[^\n]{4,}/g;
  const BRAND_AUTHOR_RE = /(?<![a-z0-9])(?:house|home|homes|land|tincity|goc\s+tro|ccmn|bds|bat\s+dong\s+san|homestay|cho\s+thue|phong\s+tro|studio|realty)(?![a-z0-9])/;

  const BUYER_FIRST_PERSON_RE = /(?<![a-z0-9])(?:em|e|minh|mk|toi|tui|nhom\s+em|nhom\s+minh|bon\s+em|2\s+(?:dua|ban|chi\s+em|ae|vc)|vo\s+chong|vc\s+(?:em|minh))\s+(?:dang\s+|muon\s+|can\s+|tim\s+)?(?:can\s+|muon\s+|dang\s+)?(?:tim|thue|mua|kiem)\s+(?:mua\s+|thue\s+|tim\s+)?(?:phong|tro|nha|dat|can|chung\s+cu|studio|1n1k|2n1k|ccmn|mat\s+bang)/;
  const BUYER_DIRECT_START_RE = /^[\W_]*(?:can\s+tim|tim\s+(?:phong|tro|nha|dat|can|mua|thue|studio|1n1k|2n1k|ccmn)|can\s+(?:mua|thue|phong|tro)|muon\s+(?:mua|thue)|dang\s+(?:tim|kiem)\s+(?:phong|tro|nha|mua|thue)|ai\s+(?:co|con)\s+(?:phong|nha|can)|bac\s+nao\s+(?:co|con)\s+(?:phong|nha|can)|con\s+(?:phong|can)\s+nao|nho\s+(?:ae|anh\s+chi|moi\s+nguoi|mn)\s+tim)/;
  const BUYER_BUDGET_CUE_RE = /(?:\b(?:tai\s+chinh|tc|ngan\s+sach)\s*[:~<>=]?\s*(?:duoi|tam|quanh|khoang|tu|<=?|\d)|(?:duoi|<|tam|quanh|khoang)\s*\d+(?:[.,]\d+)?\s*(?:tr|trieu|m\d?|cu|ty|ti))/;
  const BUYER_REQ_CUE_RE = /(?:\b(?:yeu\s+cau|uu\s+tien|mong\s+muon)\s*[:\s]|\bo\s+(?:1\s+minh|mot\s+minh|2\s+nguoi|hai\s+nguoi|gia\s+dinh)\b|\b(?:khong|ko|k|kg)\s+o\s+ghep\b|\b(?:chuyen\s+vao|don\s+vao|can\s+o)\s+(?:dau|cuoi|giua|tuan|thang)|\b(?:khong|ko|k)\s+a\b|\b(?:voi|nhe)\s+a\b)/;
  const BUYER_QUESTION_RE = /\b(?:ai\s+(?:co|biet|con)|bac\s+nao\s+(?:co|con)|co\s+(?:anh\s+chi|ai|bac)\s+nao|cho\s+(?:em|minh)\s+hoi|nho\s+(?:mn|moi\s+nguoi|ae|anh\s+chi))\b/;

  const ROOMMATE_POST_RE = /(?<![a-z0-9])(?:o ghep|tim ban o ghep|tim nu o ghep|tim nam o ghep|tim ban cung phong|nhuong phong|nhuong lai phong|pass phong|pass lai phong|pass tro|sang nhuong phong)(?![a-z0-9])/;
  const NEG_OGHEP_POST_RE = /(?<![a-z0-9])(?:khong|ko|k|kg)\s+o\s+ghep(?![a-z0-9])/;

  const stripSaleBait = (tLines) => {
    let out = tLines;
    for (const re of BAIT_STRIP_RES) out = out.replace(re, " ");
    return out.replace(/\s+/g, " ").trim();
  };

  const SALE_HARD_RES = SALE_HARD_PHRASES.map((k) => new RegExp(`(?<![a-z0-9])${escRe(k)}(?![a-z0-9])`));
  const SALE_BUZZ_RES = SALE_BUZZ_PHRASES.map((k) => new RegExp(`(?<![a-z0-9])${escRe(k)}(?![a-z0-9])`));

  const looksLikeListing = (t, author = "") => {
    const f = fold(t);
    const fLines = foldKeepLines(t);
    const fClean = stripSaleBait(fLines);
    if (SPAM_CLOAK_RE.test(f)) return true;
    if (NON_BDS_SERVICE.some((k) => f.includes(k))) return true;
    if (LISTING_START_RE.test(f)) return true;

    let saleScore = 0;
    if (LANDLORD_OFFER_RE.test(f) && !SEEKER_BEFORE_OFFER_RE.test(f)) saleScore += 5;
    if (SELF_INVENTORY_RE.test(f)) saleScore += 5;
    if (EMPTY_OR_OPENING_RE.test(f)) saleScore += 5;
    if (BROKER_SERVICE_RE.test(f)) saleScore += 5;
    if (AUDIENCE_CALLOUT_RE.test(f)) saleScore += 4;

    let hardHits = 0;
    for (let i = 0; i < SALE_HARD_RES.length; i++) {
      if (SALE_HARD_RES[i].test(f)) hardHits++;
    }
    if (hardHits >= 1) saleScore += Math.min(8, hardHits * 4);

    if (SELLER_CTA_RE.test(f)) saleScore += 3;
    if (SELLER_CONTACT_LABEL_RE.test(fLines)) saleScore += 3;
    if (EXACT_ADDR_RE.test(fLines)) saleScore += 2;
    const headings = fLines.match(LISTING_HEADING_RE) || [];
    if (headings.length) saleScore += Math.min(4, headings.length * 2);
    if (UTILITY_SPEC_RE.test(f)) saleScore += 3;
    if (MAX_OCCUPANTS_RE.test(f)) saleScore += 2;

    let buzzHits = 0;
    for (let i = 0; i < SALE_BUZZ_RES.length; i++) {
      if (SALE_BUZZ_RES[i].test(f)) buzzHits++;
    }
    if (buzzHits >= 1) saleScore += Math.min(5, buzzHits <= 2 ? buzzHits * 2 : buzzHits + 2);
    if ((f.match(HASHTAG_RE) || []).length >= 2 || PRICE_TAG_OR_CHAIN_RE.test(f)) saleScore += 3;
    if ((fLines.match(BULLET_SPEC_LINE_RE) || []).length >= 3) saleScore += 2;
    if (author && BRAND_AUTHOR_RE.test(fold(author))) saleScore += 2;

    let buyerScore = 0;
    if (BUYER_FIRST_PERSON_RE.test(fClean)) buyerScore += 5;
    if (BUYER_DIRECT_START_RE.test(fClean)) buyerScore += 4;
    if (BUYER_BUDGET_CUE_RE.test(fClean)) buyerScore += 2;
    if (BUYER_REQ_CUE_RE.test(fClean)) buyerScore += 2;
    if (BUYER_QUESTION_RE.test(fClean)) buyerScore += 2;

    if (saleScore >= 4 && buyerScore < 4) return true;
    if (saleScore >= 6 && saleScore >= buyerScore) return true;
    if (saleScore >= 4 && saleScore > buyerScore + 1) return true;
    if (buyerScore === 0 && saleScore >= 2) return true;
    return false;
  };

  const looksLikeRoommatePost = (t) => {
    const f = fold(t).replace(NEG_OGHEP_POST_RE, "");
    return ROOMMATE_POST_RE.test(f);
  };

  const BDS_CONTEXT_RE = /(?<![a-z0-9])(?:nha|dat|phong|tro|can\s+ho|chung\s+cu|ccmn|studio|1n1k|2n1k|mat\s+bang|bds|bat\s+dong\s+san|tang|m2|so\s+do|chdv|nguyen\s+can)(?![a-z0-9])/;
  const COMMENT_PITCH_RE = /(?<![a-z0-9])(?:con\s+trong|dang\s+sale|gia\s+hoc\s+sinh|don\s+vao\s+ngay|chu\s+tro|mien\s+phi\s+wifi|bao\s+gom\s+dien\s+nuoc|ben\s+minh\s+co\s+phong|ben\s+em\s+co\s+phong|ib\s+minh\s+gui\s+anh|ho\s+tro\s+tim\s+phong|tincity|90land)(?![a-z0-9])/;

  const looksLikeBuyer = (t) => {
    const f = fold(t);
    if (f.length < 12 || f.length > 2500) return false;
    if (!BDS_CONTEXT_RE.test(f)) return false;
    const fClean = stripSaleBait(foldKeepLines(t));
    return PREFILTER.some((k) => !POST_IGNORE_PREFILTER.has(k) && fClean.includes(k));
  };

  const isGenuineBuyerPost = (t, author = "") => {
    if (!looksLikeBuyer(t)) return false;
    if (looksLikeListing(t, author)) return false;
    if (looksLikeRoommatePost(t)) return false;
    return true;
  };

  const looksLikeCommentLead = (t) => {
    const f = fold(t);
    const fLines = foldKeepLines(t);
    if (f.length < 2 || f.length > 2500) return false;
    if (SELLER_REPLY_RE.test(f)) return false;
    if (LANDLORD_OFFER_RE.test(f) || SELF_INVENTORY_RE.test(f) || EMPTY_OR_OPENING_RE.test(f) || SELLER_CONTACT_LABEL_RE.test(fLines) || COMMENT_PITCH_RE.test(f)) return false;
    if (looksLikeBuyer(t)) return true;
    if (f.length <= 180 && HOT_COMMENT_RES.some((re) => re.test(f))) return true;
    return false;
  };

  const processed = new WeakSet();
  const clickedSeeMore = new WeakSet();
  const expandedPostsSet = new WeakSet();
  const buyerPostRoots = new WeakSet();
  const postMeta = new WeakMap();
  const buyerPostEls = [];
  const sentKeys = new Set();
  const commentQueue = [];
  const commentedIds = new Set();
  let commentProcessing = false;
  let pendingBatchSends = 0;
  const rnd = (a, b) => a + Math.random() * (b - a);

  let totalScannedPage = 0;
  let totalScannedPosts = 0;
  let totalSentPage = 0;
  let popupRetryCount = 0;
  let expandWaitRetries = 0;
  let lastScrollY = -1;
  let stagnantCycles = 0;
  let lastBridgeOk = true;
  let nextTimer = null;
  let cycleRunning = false;
  let lastCycleTs = 0;
  let lastUrl = location.href;
  let lastDiag = "";

  // ---------------- HUY HIỆU TRẠNG THÁI NHỎ TRÊN TAB (an toàn với Trusted Types của Facebook) ----------------
  let badgeEl = null;
  let badgeDot = null;
  let badgeTxt = null;
  function updateBadge(state, detail) {
    try {
      const mount = document.body || document.documentElement;
      if (!mount) return;
      if (!badgeEl || !mount.contains(badgeEl)) {
        const old = document.getElementById("__ph_badge");
        if (old) old.remove();
        badgeEl = document.createElement("div");
        badgeEl.id = "__ph_badge";
        badgeEl.style.cssText =
          "position:fixed;left:12px;bottom:12px;z-index:2147483647;pointer-events:none;" +
          "background:rgba(11,17,28,0.92);color:#eef2f8;border:1px solid #2b3a54;" +
          "border-radius:999px;padding:5px 11px;font:600 11px/1.3 'Segoe UI',system-ui,sans-serif;" +
          "box-shadow:0 2px 10px rgba(0,0,0,0.45);display:flex;align-items:center;gap:6px;";
        badgeDot = document.createElement("span");
        badgeDot.style.cssText = "width:8px;height:8px;border-radius:50%;background:#92a0b6;display:inline-block;flex-shrink:0;";
        badgeTxt = document.createElement("span");
        badgeEl.appendChild(badgeDot);
        badgeEl.appendChild(badgeTxt);
        mount.appendChild(badgeEl);
      }
      const colors = { ok: "#3ddc84", wait: "#92a0b6", pause: "#f5b042", err: "#ff6b6b", view: "#4cc2ff" };
      badgeDot.style.background = colors[state] || colors.wait;
      const t = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      badgeTxt.textContent = `PropHunter v${VERSION} · ${detail} · ${t}`;
    } catch (e) {}
  }

  function isScannableFbUrl() {
    if (platform !== "facebook") return true;
    const p = location.pathname || "";
    return p.startsWith("/groups/") || p.startsWith("/search/");
  }

  let lastAuthAlertTs = 0;
  let lastAuthAlertReason = "";

  function detectAuthIssue() {
    const p = (location.pathname || "").toLowerCase();
    if (/\/checkpoint(\/|$)/.test(p)) return "Bị Checkpoint / Xác minh tài khoản";
    if (/\/(two_step_verification|two_factor)(\/|$)/.test(p)) return "Yêu cầu xác minh 2 bước (2FA)";
    if (/\/(login|accounts\/login|recover)(\/|$)/.test(p)) return "Bị văng nick (đang ở trang đăng nhập)";
    if (document.querySelector('form#login_form, input[name="pass"][type="password"], input[type="password"]')) {
      return "Bị văng nick (hiện khung đăng nhập)";
    }
    return "";
  }

  function maybeSendAuthAlert(reason) {
    const now = Date.now();
    if (reason === lastAuthAlertReason && now - lastAuthAlertTs < 900000) return;
    lastAuthAlertTs = now;
    lastAuthAlertReason = reason;
    try {
      chrome.runtime.sendMessage(
        {
          type: "prophunter_auth_alert",
          payload: { platform, reason, url: location.href }
        },
        () => void chrome.runtime.lastError
      );
    } catch (e) {}
  }

  function isFbPostUrl(urlStr) {
    try {
      const u = new URL(urlStr, location.origin);
      const p = u.pathname;
      return /\/(permalink|posts)\//i.test(p) || /\/photo(\/|$)/i.test(p) ||
        u.searchParams.has("multi_permalinks") || u.searchParams.has("story_fbid") || u.searchParams.has("comment_id");
    } catch (e) {
      return false;
    }
  }

  function detectManualViewTab() {
    try {
      if (sessionStorage.getItem("__ph_manual_view") === "1") return true;
      if (/[#&?]ph_view=1\b/i.test(location.href)) {
        sessionStorage.setItem("__ph_manual_view", "1");
        return true;
      }
      // Nếu tab mở thẳng vào 1 bài viết lẻ trên Facebook/Threads/Instagram -> giữ nguyên để người dùng xem, không tự quét/đẩy về nhóm
      if (platform === "facebook" && isFbPostUrl(location.href)) {
        sessionStorage.setItem("__ph_manual_view", "1");
        return true;
      }
      if (platform === "threads" && /\/post\//i.test(location.pathname)) {
        sessionStorage.setItem("__ph_manual_view", "1");
        return true;
      }
    } catch (e) {}
    return false;
  }

  // Nếu đây là tab mở riêng từ Dashboard / Telegram để xem bài gốc -> tuyệt đối không tự cuộn, không tải lại, không đóng popup
  if (detectManualViewTab()) {
    updateBadge("view", "Tab xem bài (đã tách khỏi luồng quét)");
    return;
  }

  function ensureChronoGroupUrl(urlStr) {
    try {
      const u = new URL(urlStr, location.origin);
      if (!u.hostname.includes("facebook.com")) return urlStr;
      const parts = u.pathname.split("/").filter(Boolean);
      if (parts.length === 2 && parts[0] === "groups" && !["feed", "discover", "joins", "create"].includes(parts[1].toLowerCase())) {
        u.searchParams.set("sorting_setting", "CHRONOLOGICAL");
        return u.toString();
      }
    } catch (e) {}
    return urlStr;
  }

  function computeSafeFeedUrl() {
    if (platform !== "facebook") return location.href;
    if (!isScannableFbUrl()) return location.href;
    if (!isFbPostUrl(location.href)) return ensureChronoGroupUrl(location.href);
    const m = location.pathname.match(/^(\/groups\/[^/]+)\//);
    if (m && m[1].toLowerCase() !== "/groups/feed") {
      return `${location.origin}${m[1]}/?sorting_setting=CHRONOLOGICAL`;
    }
    return `${location.origin}/groups/feed/`;
  }

  let SAFE_FEED_URL = computeSafeFeedUrl();

  function reloadFeed() {
    if (platform === "facebook") {
      if (!isScannableFbUrl()) return;
      const target = isFbPostUrl(location.href) ? SAFE_FEED_URL : ensureChronoGroupUrl(location.href);
      if (target !== location.href) {
        location.replace(target);
        return;
      }
    }
    location.reload();
  }

  function parseAge(text) {
    let t = (text || "").trim().toLowerCase();
    if (!t || t.length > 35) return null;
    t = t.replace(/\s+(trước|truoc|ago)$/, "").trim();
    if (/^(vừa xong|vua xong|just now|bây giờ)$/.test(t)) return 0.02;
    let m = t.match(/^(?:khoảng\s+|about\s+)?(\d+)\s*(giây|phút|giờ|ngày|tuần|tháng|năm)/);
    if (m) {
      const n = +m[1];
      return { "giây": n / 3600, "phút": n / 60, "giờ": n, "ngày": n * 24, "tuần": n * 168, "tháng": n * 720, "năm": n * 8760 }[m[2]];
    }
    if (/^hôm qua/.test(t) || /^yesterday/.test(t)) return 30;
    m = t.match(/^(\d+)\s*(s|m|h|d|w|y)$/);
    if (m) {
      const n = +m[1];
      return { s: n / 3600, m: n / 60, h: n, d: n * 24, w: n * 168, y: n * 8760 }[m[2]];
    }
    return null;
  }

  // ---------------- FACEBOOK ----------------
  const POST_MSG_SEL = 'div[data-ad-preview="message"], div[data-ad-comet-preview="message"], div[data-ad-rendering-role="story_message"]';
  const ACTION_BTN_SEL = [
    '[role="button"][aria-label="Thích"]',
    '[role="button"][aria-label="Like"]',
    '[role="button"][aria-label="Bình luận"]',
    '[role="button"][aria-label="Leave a comment"]',
    '[role="button"][aria-label="Viết bình luận"]',
    '[role="button"][aria-label="Comment"]'
  ].join(", ");

  const UI_NOISE = new Set([
    "thich", "binh luan", "chia se", "tham gia", "theo doi", "dang theo doi", "xem them", "see more",
    "phu hop nhat", "tat ca binh luan", "moi nhat", "xem them binh luan", "viet binh luan", "tra loi",
    "gui", "like", "comment", "share", "join", "follow", "following", "reply", "most relevant", "newest",
    "tac gia", "author", "fan cung", "top fan", "thanh vien an danh", "an danh", "anonymous member",
    "anonymous participant", "nguoi tham gia an danh", "viet binh luan cong khai...", "viet cau tra loi...",
    "binh luan duoi ten", "gui tin nhan", "nhan tin", "message", "tat ca cam xuc:", "facebook",
    "xem them cau tra loi", "an bot", "thu gon", "xem ban dich", "luu bai viet"
  ]);

  function getElText(el) {
    if (!el) return "";
    const t = (el.innerText || "").trim();
    if (t) return t;
    return (el.textContent || "").trim();
  }

  function getRawTextLen(el) {
    return el && el.textContent ? el.textContent.length : 0;
  }

  // CHỈ coi là bình luận nếu có aria-label "Bình luận/Trả lời/Comment/Reply"
  // HOẶC là div[role="article"] lồng bên trong một div[role="article"] khác.
  // KHÔNG bao giờ suy diễn bài chính là bình luận chỉ vì bên trong có link comment_id=!
  function isCommentArticle(el) {
    if (!el || el.nodeType !== 1 || el.getAttribute("role") !== "article") return false;
    const label = fold(el.getAttribute("aria-label") || "");
    if (/^(binh luan|tra loi|comment|reply)\b/.test(label)) return true;
    if (el.parentElement && el.parentElement.closest('div[role="article"]')) return true;
    return false;
  }

  function isInsideComment(node, root) {
    let cur = node;
    while (cur && cur !== root) {
      if (isCommentArticle(cur)) return true;
      cur = cur.parentElement;
    }
    return false;
  }

  function fbProfileUrl(href) {
    try {
      const u = new URL(href, location.origin);
      let m = u.pathname.match(/\/groups\/[^/]+\/user\/(\d+)/);
      if (m) return `https://www.facebook.com/profile.php?id=${m[1]}`;
      if (u.pathname === "/profile.php") {
        const id = u.searchParams.get("id");
        return id ? `https://www.facebook.com/profile.php?id=${id}` : "";
      }
      if (/\/(groups|posts|permalink|photo|photos|videos|reel|watch|hashtag|events|stories|share|marketplace|search)(\/|$)/.test(u.pathname)) return "";
      const seg = u.pathname.split("/").filter(Boolean);
      if (seg[0] === "people" && seg.length >= 3) return `https://www.facebook.com/people/${seg[1]}/${seg[2]}`;
      if (seg.length === 1) return `https://www.facebook.com/${seg[0]}`;
    } catch (e) {}
    return "";
  }

  function isContainerTooBig(el) {
    if (!el || el === document.body || el === document.documentElement) return true;
    const role = el.getAttribute("role");
    if (role === "feed" || role === "main" || role === "navigation" || role === "banner") return true;
    return false;
  }

  function findPostRootFromNode(node, allowDialog) {
    const inDialog = !!node.closest('div[role="dialog"]');
    if (inDialog && !allowDialog) return null;
    if (inDialog) {
      const dlg = node.closest('div[role="dialog"]');
      const art = node.closest('div[role="article"]');
      if (art && !isCommentArticle(art) && dlg.contains(art)) return art;
      return dlg;
    }
    const pos = node.closest('div[aria-posinset]');
    if (pos && !pos.closest('div[role="dialog"]')) return pos;
    const unit = node.closest('div[data-pagelet^="FeedUnit"]');
    if (unit && !unit.closest('div[role="dialog"]')) return unit;
    const art = node.closest('div[role="article"]');
    if (art && !isCommentArticle(art) && !art.closest('div[role="dialog"]')) return art;
    const feed = node.closest('div[role="feed"]');
    if (feed && !feed.closest('div[role="dialog"]')) {
      let cur = node;
      let best = null;
      while (cur && cur.parentElement && cur.parentElement !== feed) {
        if (cur.parentElement.children.length >= 2) best = cur;
        cur = cur.parentElement;
      }
      if (cur && cur.parentElement === feed) {
        const len = getRawTextLen(cur);
        if (len <= 6000) return cur;
        if (best && getRawTextLen(best) <= 6000) return best;
      }
    }
    // Leo ngược tìm thẻ bài viết gần nhất (có tiêu đề/tác giả/link bài hoặc nút hành động)
    let cur = node.parentElement;
    let fallback = null;
    for (let i = 0; i < 14 && cur && !isContainerTooBig(cur); i++) {
      const len = getRawTextLen(cur);
      if (len > 6000) break;
      const hasHeader = !!cur.querySelector('h2, h3, h4, [data-ad-rendering-role="profile_name"], a[href*="/posts/"], a[href*="/permalink/"], a[href*="/user/"]');
      const hasAction = !!cur.querySelector(ACTION_BTN_SEL);
      if (hasHeader && hasAction && len >= 20) return cur;
      if ((hasHeader || hasAction) && len >= 20) fallback = cur;
      cur = cur.parentElement;
    }
    return fallback || node.parentElement || node;
  }

  function collectFbPostRoots(scopeRoot) {
    const isDlgScope = !!(scopeRoot && scopeRoot !== document);
    const rootDoc = scopeRoot || document;
    const mainScope = isDlgScope ? scopeRoot : (document.querySelector('div[role="main"]') || document);
    const set = new Set();

    // 1. Khối chứa nội dung bài viết chuẩn
    rootDoc.querySelectorAll(POST_MSG_SEL).forEach((msg) => {
      if (!isDlgScope && msg.closest('div[role="dialog"]')) return;
      const art = msg.closest('div[role="article"]');
      if (art && isCommentArticle(art)) return;
      const root = findPostRootFromNode(msg, isDlgScope);
      if (root && (isDlgScope || !root.closest('div[role="dialog"]'))) set.add(root);
    });

    // 1b. Khối bài viết chữ đè trên nền ảnh màu (như bài meomeo1668)
    mainScope.querySelectorAll('div[style*="background-image"], div[style*="background-color"]').forEach((bg) => {
      if (!isDlgScope && bg.closest('div[role="dialog"]')) return;
      const art = bg.closest('div[role="article"]');
      if (art && isCommentArticle(art)) return;
      const rawLen = getRawTextLen(bg);
      if (rawLen < 12 || rawLen > 600) return;
      const rect = bg.getBoundingClientRect ? bg.getBoundingClientRect() : { width: 300, height: 150 };
      if (rect.width < 180 || rect.height < 80) return;
      const root = findPostRootFromNode(bg, isDlgScope);
      if (root && (isDlgScope || !root.closest('div[role="dialog"]'))) set.add(root);
    });

    if (isDlgScope) {
      if (set.size === 0) set.add(scopeRoot);
      const arr = [...set];
      return arr.filter((el) => !arr.some((other) => other !== el && el.contains(other)));
    }

    // 2. Các thẻ bài viết chuẩn trên feed / search
    mainScope.querySelectorAll('div[aria-posinset], div[data-pagelet^="FeedUnit"]').forEach((el) => {
      if (!el.closest('div[role="dialog"]')) set.add(el);
    });
    mainScope.querySelectorAll('div[role="article"]').forEach((el) => {
      if (el.closest('div[role="dialog"]')) return;
      if (!isCommentArticle(el)) set.add(el);
    });

    // 3. Duyệt con của div[role="feed"] (kể cả khi Facebook bọc thêm 1-3 lớp div trung gian)
    mainScope.querySelectorAll('div[role="feed"]').forEach((feed) => {
      if (feed.closest('div[role="dialog"]')) return;
      let listBox = feed;
      for (let depth = 0; depth < 3; depth++) {
        const elemKids = [...listBox.children].filter((c) => c.nodeType === 1);
        if (elemKids.length === 1 && getRawTextLen(elemKids[0]) > 200) {
          listBox = elemKids[0];
        } else {
          break;
        }
      }
      [...listBox.children].forEach((child) => {
        if (child.nodeType !== 1) return;
        const inner = child.querySelector('div[aria-posinset], div[data-pagelet^="FeedUnit"]');
        if (inner) {
          set.add(inner);
          return;
        }
        const txtLen = getRawTextLen(child);
        const hasChildRoot = [...set].some((r) => child.contains(r));
        if (!hasChildRoot && txtLen >= 18 && txtLen <= 8000) {
          set.add(child);
        }
      });
    });

    // 4. Dự phòng mạnh nhất: bám theo thanh nút Thích / Bình luận và link bài viết trong div[role="main"]
    // Giúp bắt 100% bài đăng ngay cả khi Facebook bỏ hết role="article", role="feed", aria-posinset và data-ad-preview!
    if (set.size < 2) {
      mainScope.querySelectorAll(ACTION_BTN_SEL).forEach((btn) => {
        if (btn.closest('div[role="dialog"]')) return;
        const art = btn.closest('div[role="article"]');
        if (art && isCommentArticle(art)) return;
        const root = findPostRootFromNode(btn, false);
        if (root && !isContainerTooBig(root) && !root.closest('div[role="dialog"]')) {
          const len = getRawTextLen(root);
          if (len >= 18 && len <= 8000) set.add(root);
        }
      });
    }

    const arr = [...set].filter((el) => !isContainerTooBig(el));
    // Chỉ loại bỏ khối bao ngoài nếu bên trong chứa 2+ khối bài viết riêng biệt, hoặc chứa 1 khối bài viết mạnh hơn
    const isStrongPost = (el) =>
      el.hasAttribute("aria-posinset") ||
      (el.getAttribute("data-pagelet") || "").startsWith("FeedUnit") ||
      (el.getAttribute("role") === "article" && !isCommentArticle(el)) ||
      !!el.querySelector(POST_MSG_SEL);

    return arr.filter((el) => {
      const innerMatches = arr.filter((other) => other !== el && el.contains(other));
      if (innerMatches.length === 0) return true;
      if (innerMatches.length >= 2) return false;
      return !innerMatches.some((other) => isStrongPost(other));
    });
  }

  function fbOwnAnchors(root, isComment) {
    return [...root.querySelectorAll("a[href]")].filter((a) => {
      if (isComment) return a.closest('div[role="article"]') === root;
      return !isInsideComment(a, root);
    });
  }

  function isNoiseLine(txt) {
    if (!txt) return true;
    const f = fold(txt);
    if (!f || f.length <= 1) return true;
    if (UI_NOISE.has(f)) return true;
    if (parseAge(txt) !== null) return true;
    if (/^\d[\d.,kKmM\s]*$/.test(f)) return true;
    if (/^\d+\s*(binh luan|luot chia se|luot xem|comments?|shares?|views?|nguoi)$/.test(f)) return true;
    if (/^(tat ca cam xuc|viet binh luan|binh luan duoi ten)/.test(f)) return true;
    return false;
  }

  function fbOwnText(root, isComment) {
    if (!isComment) {
      const msgs = [...root.querySelectorAll(POST_MSG_SEL)].filter((m) => !isInsideComment(m, root));
      if (msgs.length) {
        const primary = cleanPostText(getElText(msgs[0]));
        if (primary.length >= 5) return primary;
      }
      // Bắt trực tiếp bài viết chữ đè trên nền ảnh màu (như meomeo1668)
      const bgCards = [...root.querySelectorAll('div[style*="background-image"], div[style*="background-color"]')]
        .filter((bg) => !isInsideComment(bg, root))
        .map((bg) => getElText(bg))
        .filter((txt) => txt.length >= 12 && txt.length <= 600 && !isNoiseLine(txt));
      if (bgCards.length) {
        bgCards.sort((a, b) => b.length - a.length);
        return bgCards[0];
      }
    }

    // Quét các thẻ dir="auto" nhưng lọc trùng theo tập đã giữ lại (không để cha bị loại làm rụng con)
    const candidates = [...root.querySelectorAll('div[dir="auto"], span[dir="auto"]')]
      .filter((d) => (isComment ? d.closest('div[role="article"]') === root : !isInsideComment(d, root)))
      .filter((d) => {
        if (!isComment && d.closest('h1, h2, h3, h4, [data-ad-rendering-role="profile_name"]')) return false;
        const btn = d.closest('[role="button"]');
        if (btn) {
          const btxt = getElText(btn);
          if (btxt.length < 30 || UI_NOISE.has(fold(btxt))) return false;
        }
        return true;
      });

    const kept = candidates.filter((d) => !candidates.some((other) => other !== d && other.contains(d)));
    const parts = kept.map((d) => getElText(d)).filter((txt) => !isNoiseLine(txt));
    const joined = cleanPostText(parts.join("\n"));
    if (joined.length >= (isComment ? 2 : 5)) return joined;

    // Dự phòng cuối cùng: đọc toàn bộ văn bản hiển thị trong khối bài (loại bỏ bình luận, tiêu đề tác giả và dòng giao diện)
    if (!isComment) {
      const clone = root.cloneNode(true);
      clone.querySelectorAll('h1, h2, h3, h4, [data-ad-rendering-role="profile_name"], form, svg, script, style').forEach((n) => n.remove());
      clone.querySelectorAll('div[role="article"]').forEach((a) => {
        const lbl = fold(a.getAttribute("aria-label") || "");
        if (/^(binh luan|tra loi|comment|reply)\b/.test(lbl)) a.remove();
      });
      clone.querySelectorAll('[role="button"]').forEach((b) => {
        if (getElText(b).length < 30) b.remove();
      });
      const rawLines = (clone.textContent || "").split(/\r?\n/).map((s) => s.trim()).filter((s) => !isNoiseLine(s));
      const dedup = [];
      for (const ln of rawLines) {
        if (!dedup.includes(ln)) dedup.push(ln);
      }
      const fbFallback = cleanPostText(dedup.join("\n"));
      if (fbFallback.length >= 5) return fbFallback.slice(0, 2000);
    }
    return joined;
  }

  function fbAuthor(root, isComment) {
    const anchors = fbOwnAnchors(root, isComment);
    const isUsableName = (name) => {
      if (!name || name.length < 2 || name.length > 70 || name.includes("\n")) return false;
      if (parseAge(name) !== null) return false;
      if (UI_NOISE.has(fold(name))) return false;
      return true;
    };

    if (!isComment) {
      for (const a of anchors) {
        if (!a.closest('h2, h3, h4, [data-ad-rendering-role="profile_name"]')) continue;
        const name = getElText(a);
        if (!isUsableName(name)) continue;
        const url = fbProfileUrl(a.getAttribute("href"));
        if (url) return { author: name, authorUrl: url };
      }
    }

    for (const a of anchors) {
      const name = getElText(a);
      if (!isUsableName(name)) continue;
      const url = fbProfileUrl(a.getAttribute("href"));
      if (url) return { author: name, authorUrl: url };
    }

    // Dự phòng cho thành viên ẩn danh / dùng biệt danh nhóm (như KindRaccoon3913, meomeo1668)
    if (!isComment) {
      const nameEls = [...root.querySelectorAll('[data-ad-rendering-role="profile_name"] span, [data-ad-rendering-role="profile_name"] strong, h2 strong, h3 strong, h4 strong, h3 span, h4 span')];
      for (const el of nameEls) {
        if (isInsideComment(el, root)) continue;
        const link = el.closest("a[href]");
        if (link && /\/groups\/[^/]+\/?(\?|$)/.test(link.getAttribute("href") || "")) continue;
        const name = getElText(el);
        if (isUsableName(name)) return { author: name, authorUrl: "" };
      }
    }

    return { author: "Thành viên FB", authorUrl: "" };
  }

  function fbAge(root, isComment) {
    for (const a of fbOwnAnchors(root, isComment)) {
      const age = parseAge(getElText(a)) ?? parseAge(a.getAttribute("aria-label"));
      if (age !== null) return age;
    }
    if (!isComment) {
      for (const sp of root.querySelectorAll("span[aria-label], abbr, span")) {
        if (isInsideComment(sp, root)) continue;
        const txt = sp.getAttribute("aria-label") || (sp.childElementCount === 0 ? getElText(sp) : "");
        if (!txt || txt.length > 35) continue;
        const age = parseAge(txt);
        if (age !== null) return age;
      }
    }
    return null;
  }

  function cleanFbUrl(href, stripComment) {
    try {
      const u = new URL(href, location.origin);
      if (!/^https?:$/i.test(u.protocol)) return "";
      const dropPrefixes = ["__cft__", "__tn__", "ref", "rdid", "mibextid", "paipv", "eav", "notif_id", "notif_t"];
      for (const k of [...u.searchParams.keys()]) {
        if (dropPrefixes.some((p) => k === p || k.startsWith(p + "["))) {
          u.searchParams.delete(k);
        }
      }
      if (stripComment) {
        u.searchParams.delete("comment_id");
        u.searchParams.delete("reply_comment_id");
      }
      u.hash = "";
      return u.toString();
    } catch (e) {
      return (href || "").split("&__cft__")[0];
    }
  }

  function isRealPostHref(href) {
    if (!href || href === "#" || href.endsWith("#")) return false;
    return /\/(posts|permalink)\//i.test(href) || /pfbid[a-z0-9]+/i.test(href) ||
      /[?&](?:multi_permalinks|story_fbid)=/i.test(href);
  }

  function hydrateTimestampAnchor(anchors) {
    // Facebook mới chỉ điền link /posts/... vào thẻ thời gian khi di chuột/focus vào đúng thẻ đó
    for (const a of anchors) {
      const txt = getElText(a);
      const lbl = a.getAttribute("aria-label") || "";
      if (parseAge(txt) === null && parseAge(lbl) === null) continue;
      const raw = a.getAttribute("href") || "";
      if (isRealPostHref(a.href || raw)) return a;
      try {
        a.dispatchEvent(new MouseEvent("mouseover", { bubbles: true, cancelable: true }));
        a.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true, cancelable: true }));
        a.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
      } catch (e) {}
      if (isRealPostHref(a.href || a.getAttribute("href") || "")) return a;
    }
    return null;
  }

  function fbLink(root, isComment) {
    const anchors = fbOwnAnchors(root, isComment);
    if (isComment) {
      const cLink = anchors.find((a) => /comment_id=/.test(a.href || ""));
      if (cLink) return cleanFbUrl(cLink.href, false);
      const anyC = anchors.find((a) => isRealPostHref(a.href || ""));
      if (anyC) return cleanFbUrl(anyC.href, false);
      return cleanFbUrl(location.href, false);
    }

    const pLink = anchors.find((a) => isRealPostHref(a.href || "") && !/comment_id=/.test(a.href || ""));
    if (pLink) return cleanFbUrl(pLink.href, true);

    const hydrated = hydrateTimestampAnchor(anchors);
    if (hydrated) return cleanFbUrl(hydrated.href, true);

    // Dự phòng: lấy từ link comment xem trước trong chính bài đăng rồi bỏ tham số comment_id để ra link bài gốc
    const allPostAnchors = [...root.querySelectorAll("a[href]")];
    const fromComment = allPostAnchors.find((a) => isRealPostHref(a.href || ""));
    if (fromComment) return cleanFbUrl(fromComment.href, true);

    return cleanFbUrl(location.href, true);
  }

  function findEnclosingPostMeta(cEl) {
    let cur = cEl.parentElement;
    while (cur && cur !== document.body) {
      if (postMeta.has(cur)) return postMeta.get(cur);
      if (buyerPostRoots.has(cur)) return { isBuyerPost: true, text: "", author: "", authorUrl: "" };
      cur = cur.parentElement;
    }
    return null;
  }

  function findPostDialog() {
    for (const d of document.querySelectorAll('div[role="dialog"]')) {
      const style = window.getComputedStyle(d);
      if (style.display === "none" || style.visibility === "hidden") continue;
      const rect = d.getBoundingClientRect();
      if (rect.width < 320 || rect.height < 220) continue;
      if (d.querySelector(POST_MSG_SEL) || (isFbPostUrl(location.href) && d.querySelector('div[role="article"]'))) {
        return d;
      }
    }
    return null;
  }

  function closeFbPopupIfAny() {
    if (platform !== "facebook") return false;
    const inPostUrl = isFbPostUrl(location.href);
    const dialog = findPostDialog();
    if (!inPostUrl && !dialog) {
      popupRetryCount = 0;
      return false;
    }

    // Quét nội dung trong dialog/trang bài viết lẻ trước khi đóng để không bỏ sót khách
    try {
      const rDlg = scanFacebook(dialog || document);
      if (rDlg.scanned || rDlg.items.length) send({ scanned: rDlg.scanned, items: rDlg.items });
    } catch (e) {}

    popupRetryCount++;
    const scope = dialog || document;
    const closeBtn = scope.querySelector(
      '[role="button"][aria-label="Đóng"], [role="button"][aria-label="Close"], [aria-label="Đóng"], [aria-label="Close"]'
    );
    if (closeBtn) {
      closeBtn.click();
    } else {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true }));
    }

    if (inPostUrl && popupRetryCount >= 2) {
      popupRetryCount = 0;
      location.replace(SAFE_FEED_URL);
      return true;
    }
    if (popupRetryCount >= 3) {
      popupRetryCount = 0;
      return false;
    }
    return true;
  }

  function scanFacebook(scopeRoot) {
    const isDlgScope = !!(scopeRoot && scopeRoot !== document);
    const rootDoc = scopeRoot || document;
    const isSearch = location.pathname.startsWith("/search/");
    const h1 = document.querySelector("h1");
    const baseGroup = isSearch ? "FB Search" : (h1 ? `FB: ${getElText(h1)}` : "FB Group");
    if (!isSearch && h1 && location.pathname.startsWith("/groups/") && !location.pathname.startsWith("/groups/feed")) {
      lastFbGroupInfo = { group_url: location.href, group_name: baseGroup };
    }

    const items = [];
    let scanned = 0;
    let scannedPosts = 0;
    let expandedCount = 0;
    let emptyTextCount = 0;

    // 1. Quét tất cả BÀI ĐĂNG CHÍNH trước và lưu ngữ cảnh vào postMeta
    const postRoots = collectFbPostRoots(scopeRoot);
    postRoots.forEach((postEl) => {
      if (processed.has(postEl)) return;

      // Bấm "Xem thêm" / "See more" trên bài dài (tối đa 3 bài mỗi nhịp, không bấm trong bình luận hoặc thẻ <a>)
      if (!expandedPostsSet.has(postEl)) {
        const seeMore = [...postEl.querySelectorAll('div[role="button"], span[role="button"]')]
          .find((b) => {
            if (clickedSeeMore.has(b)) return false;
            if (b.closest("a")) return false;
            if (isInsideComment(b, postEl)) return false;
            const txt = getElText(b).toLowerCase();
            return txt === "xem thêm" || txt === "see more";
          });
        if (seeMore) {
          if (expandedCount < 3) {
            clickedSeeMore.add(seeMore);
            expandedPostsSet.add(postEl);
            seeMore.click();
            expandedCount++;
          }
          return;
        }
      }

      const text = fbOwnText(postEl, false);
      if (text.length < 5) {
        emptyTextCount++;
        return;
      }
      processed.add(postEl);
      scanned++;
      scannedPosts++;

      const { author, authorUrl } = fbAuthor(postEl, false);
      const isBuyer = isGenuineBuyerPost(text, author);
      postMeta.set(postEl, { text, author, authorUrl, isBuyerPost: isBuyer });

      if (!isBuyer) return;

      const postUrl = fbLink(postEl, false);
      buyerPostRoots.add(postEl);
      buyerPostEls.push({ el: postEl, author, url: postUrl, contentFold: fold(text).slice(0, 120) });
      if (buyerPostEls.length > 60) buyerPostEls.shift();

      const key = "post|" + author + "|" + fold(text).slice(0, 140);
      if (sentKeys.has(key)) return;
      if (sentKeys.size > 2000) sentKeys.clear();
      sentKeys.add(key);

      items.push({
        platform: "facebook",
        source_type: "post",
        author,
        author_url: authorUrl,
        group: baseGroup,
        content: text,
        url: postUrl,
        age_hours: fbAge(postEl, false)
      });
    });

    // 2. Quét BÌNH LUẬN (bắt cả bình luận ngắn chốt nóng dưới bài rao bán/cho thuê + kèm ngữ cảnh bài gốc)
    if (INCLUDE_FB_COMMENTS) {
      rootDoc.querySelectorAll('div[role="article"]').forEach((cEl) => {
        if (processed.has(cEl)) return;
        if (!isDlgScope && cEl.closest('div[role="dialog"]')) return;
        if (!isCommentArticle(cEl)) return;

        const pMeta = findEnclosingPostMeta(cEl);
        if (pMeta && pMeta.isBuyerPost) {
          processed.add(cEl);
          return;
        }

        const text = fbOwnText(cEl, true);
        if (text.length < 2) return;
        processed.add(cEl);
        scanned++;
        if (!looksLikeCommentLead(text)) return;

        const { author, authorUrl } = fbAuthor(cEl, true);
        if (pMeta) {
          const sameUrl = authorUrl && pMeta.authorUrl && authorUrl === pMeta.authorUrl;
          const sameName = author !== "Thành viên FB" && pMeta.author && fold(author) === fold(pMeta.author);
          if (sameUrl || sameName) return;
        }

        const parentText = (pMeta && pMeta.text) ? pMeta.text.slice(0, 600) : "";
        const key = "comment|" + author + "|" + fold(text).slice(0, 100) + "|" + fold(parentText).slice(0, 60);
        if (sentKeys.has(key)) return;
        sentKeys.add(key);

        items.push({
          platform: "facebook",
          source_type: "comment",
          author,
          author_url: authorUrl,
          group: `${baseGroup} (Bình luận)`,
          content: text,
          parent_content: parentText,
          url: fbLink(cEl, true),
          age_hours: fbAge(cEl, true)
        });
      });
    }

    if (scanned === 0 && totalScannedPage === 0) {
      const fCnt = document.querySelectorAll('div[role="feed"]').length;
      const aCnt = document.querySelectorAll('div[role="article"]').length;
      const bCnt = document.querySelectorAll(ACTION_BTN_SEL).length;
      lastDiag = `khối:${postRoots.length}/rỗng:${emptyTextCount}/feed:${fCnt}/art:${aCnt}/btn:${bCnt}`;
    } else {
      lastDiag = "";
    }

    return { scanned, scannedPosts, items, expanded: expandedCount };
  }

  // ---------------- THREADS ----------------
  function ageFromTime(root) {
    const t = root.querySelector("time[datetime]");
    if (!t) return null;
    const ms = Date.parse(t.getAttribute("datetime"));
    return isNaN(ms) ? null : Math.max(0, (Date.now() - ms) / 3.6e6);
  }

  function scanThreads() {
    const items = [];
    let scanned = 0;
    document.querySelectorAll('div[data-pressable-container="true"]').forEach((post) => {
      if (processed.has(post)) return;
      processed.add(post);
      scanned++;
      const text = getElText(post);
      if (!looksLikeBuyer(text)) return;
      const a = post.querySelector('a[href^="/@"]');
      const author = a ? getElText(a) || a.getAttribute("href").split("/")[1] : "User Threads";
      const link = post.querySelector('a[href*="/post/"]');
      items.push({
        platform: "threads", source_type: "post",
        author, author_url: a ? new URL(a.getAttribute("href"), location.origin).href.split("?")[0] : "",
        group: "Threads Feed/Search", content: text,
        url: link ? link.href.split("?")[0] : location.href, age_hours: ageFromTime(post)
      });
    });
    return { scanned, scannedPosts: scanned, items, expanded: 0 };
  }

  // ---------------- INSTAGRAM ----------------
  function scanInstagram() {
    const items = [];
    let scanned = 0;
    document.querySelectorAll("article").forEach((article) => {
      if (processed.has(article)) return;
      processed.add(article);
      scanned++;
      const text = getElText(article);
      if (!looksLikeBuyer(text)) return;
      const a = article.querySelector("header a[href]");
      const link = article.querySelector('a[href*="/p/"], a[href*="/reel/"]');
      items.push({
        platform: "instagram", source_type: "post",
        author: a ? getElText(a) || "User Instagram" : "User Instagram",
        author_url: a ? a.href.split("?")[0] : "",
        group: "Instagram Feed", content: text,
        url: link ? link.href.split("?")[0] : location.href, age_hours: ageFromTime(article)
      });
    });
    return { scanned, scannedPosts: scanned, items, expanded: 0 };
  }

  // ---------------- TỰ COMMENT THEO MẪU ----------------
  function isVisibleEl(el) {
    if (!el || !document.contains(el)) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 12 && rect.height > 10;
  }

  function findBuyerPostElForTask(task) {
    const hint = fold(task.content_hint || "").slice(0, 80);
    const taskUrl = (task.url || "").trim();
    const hasRealUrl = isRealPostHref(taskUrl);

    if (hasRealUrl) {
      for (let i = buyerPostEls.length - 1; i >= 0; i--) {
        const item = buyerPostEls[i];
        if (!item.el || !document.contains(item.el)) continue;
        if (item.url && item.url === taskUrl) return item.el;
      }
    }

    for (let i = buyerPostEls.length - 1; i >= 0; i--) {
      const item = buyerPostEls[i];
      if (!item.el || !document.contains(item.el)) continue;
      if (hint && (item.contentFold.includes(hint.slice(0, 40)) || hint.includes(item.contentFold.slice(0, 35)))) {
        return item.el;
      }
      if (task.author && item.author === task.author && (!hint || item.contentFold.slice(0, 20) === hint.slice(0, 20))) {
        return item.el;
      }
    }
    return null;
  }

  function findCommentTextbox(scopeEl) {
    if (!scopeEl) return null;
    const boxes = [...scopeEl.querySelectorAll('div[contenteditable="true"][role="textbox"]')].filter(isVisibleEl);
    if (!boxes.length) return null;
    const isCommentLabel = (b) => {
      const lbl = fold(b.getAttribute("aria-label") || b.getAttribute("aria-placeholder") || "");
      return !lbl || lbl.includes("binh luan") || lbl.includes("comment") || lbl.includes("viet");
    };
    const isReplyLabel = (b) => {
      const lbl = fold(b.getAttribute("aria-label") || b.getAttribute("aria-placeholder") || "");
      return lbl.includes("tra loi") || lbl.includes("reply");
    };
    return boxes.find((b) => isCommentLabel(b) && !isReplyLabel(b)) ||
      boxes.find(isCommentLabel) ||
      boxes[0] ||
      null;
  }

  function findVisibleCommentDialog() {
    const dialogs = [...document.querySelectorAll('div[role="dialog"]')].filter(isVisibleEl);
    for (let i = dialogs.length - 1; i >= 0; i--) {
      const d = dialogs[i];
      const rect = d.getBoundingClientRect();
      if (rect.width < 300 || rect.height < 180) continue;
      if (findCommentTextbox(d)) return d;
    }
    return null;
  }

  function findCommentButton(postEl) {
    const direct = postEl.querySelector('[data-ad-rendering-role="comment_button"]');
    if (direct && !isInsideComment(direct, postEl)) {
      const btn = direct.closest('[role="button"]') || direct;
      if (isVisibleEl(btn)) return btn;
    }
    return [...postEl.querySelectorAll('[role="button"]')].find((b) => {
      if (isInsideComment(b, postEl) || !isVisibleEl(b)) return false;
      const lbl = fold(b.getAttribute("aria-label") || "");
      if (lbl === "binh luan" || lbl === "comment" || lbl === "leave a comment" || lbl === "viet binh luan") return true;
      const txt = fold(getElText(b));
      return txt === "binh luan" || txt === "comment";
    }) || null;
  }

  function findCommentSubmitButton(box, scopeEl) {
    const roots = [box.closest("form"), box.parentElement && box.parentElement.parentElement, scopeEl].filter(Boolean);
    for (const root of roots) {
      const focused = root.querySelector('#focused-state-composer-submit [role="button"], #focused-state-composer-submit');
      if (focused && isVisibleEl(focused) && focused.getAttribute("aria-disabled") !== "true") {
        return focused;
      }
      const btns = [...root.querySelectorAll('[role="button"], button')].filter((b) => {
        if (!isVisibleEl(b) || b.getAttribute("aria-disabled") === "true" || b.disabled) return false;
        const lbl = fold(b.getAttribute("aria-label") || "");
        return lbl === "binh luan" || lbl === "comment" || lbl === "gui" || lbl === "send" || lbl === "dang" || lbl === "post";
      });
      if (btns.length) return btns[btns.length - 1];
    }
    return null;
  }

  function insertTextIntoCommentBox(box, text) {
    const targetSnippet = fold(text).slice(0, 20);
    const hasInserted = () => {
      const cur = fold(getElText(box));
      return cur.length > 0 && (!targetSnippet || cur.includes(targetSnippet));
    };

    try {
      box.click();
      box.focus();
      const sel = window.getSelection();
      if (sel) {
        const range = document.createRange();
        range.selectNodeContents(box);
        range.collapse(false);
        sel.removeAllRanges();
        sel.addRange(range);
      }
      document.execCommand("selectAll", false, null);
      document.execCommand("insertText", false, text);
    } catch (e) {}

    if (hasInserted()) return true;

    // Dự phòng cho trình soạn thảo Lexical mới của Facebook (nghe sự kiện beforeinput / paste)
    try {
      box.focus();
      box.dispatchEvent(new InputEvent("beforeinput", {
        inputType: "insertText",
        data: text,
        bubbles: true,
        cancelable: true
      }));
    } catch (e) {}

    if (hasInserted()) return true;

    try {
      box.focus();
      const dt = new DataTransfer();
      dt.setData("text/plain", text);
      box.dispatchEvent(new ClipboardEvent("paste", {
        clipboardData: dt,
        bubbles: true,
        cancelable: true
      }));
    } catch (e) {}

    return hasInserted();
  }

  function closeDialogSilently(dlg) {
    if (!dlg || !document.contains(dlg)) return;
    const closeBtn = dlg.querySelector(
      '[role="button"][aria-label="Đóng"], [role="button"][aria-label="Close"], [aria-label="Đóng"], [aria-label="Close"]'
    );
    if (closeBtn) {
      closeBtn.click();
    } else {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true }));
    }
  }

  function submitFbComment(postEl, text) {
    return new Promise((resolve) => {
      try {
        postEl.scrollIntoView({ behavior: "smooth", block: "center" });
      } catch (e) {}

      const typeAndSend = (box, scopeEl, openedDialog) => {
        if (!box) return resolve({ ok: false, reason: "Không tìm thấy ô nhập bình luận" });
        try {
          box.scrollIntoView({ behavior: "smooth", block: "center" });
        } catch (e) {}

        const inserted = insertTextIntoCommentBox(box, text);
        if (!inserted) {
          if (openedDialog) closeDialogSilently(openedDialog);
          return resolve({ ok: false, reason: "Không nhập được chữ vào ô bình luận (Lexical)" });
        }

        const snippet = fold(text).slice(0, 20);
        const isCleared = () => {
          if (!document.contains(box)) return true;
          const cur = fold(getElText(box));
          return cur.length === 0 || (snippet && !cur.includes(snippet));
        };

        const dispatchEnter = () => {
          try {
            box.focus();
            const enterOpts = { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true };
            box.dispatchEvent(new KeyboardEvent("keydown", enterOpts));
            box.dispatchEvent(new KeyboardEvent("keypress", enterOpts));
            box.dispatchEvent(new KeyboardEvent("keyup", enterOpts));
          } catch (e) {}
        };

        setTimeout(() => {
          try {
            const submitBtn = findCommentSubmitButton(box, scopeEl);
            if (submitBtn) {
              submitBtn.click();
            } else {
              dispatchEnter();
            }

            setTimeout(() => {
              if (!isCleared()) {
                // Thử dự phòng thêm 1 lần bằng Enter hoặc nút Gửi nếu vẫn còn chữ trong ô
                const retryBtn = findCommentSubmitButton(box, scopeEl);
                if (retryBtn) retryBtn.click();
                dispatchEnter();
              }

              setTimeout(() => {
                const ok = isCleared();
                if (openedDialog) {
                  setTimeout(() => closeDialogSilently(openedDialog), 600);
                }
                resolve(ok ? { ok: true } : { ok: false, reason: "Đã nhập nhưng nút gửi/Enter không gửi được bình luận" });
              }, 1100);
            }, 700);
          } catch (e) {
            if (openedDialog) closeDialogSilently(openedDialog);
            resolve({ ok: false, reason: "Lỗi khi gửi bình luận: " + String(e) });
          }
        }, 550);
      };

      const inlineBox = findCommentTextbox(postEl);
      if (inlineBox) {
        setTimeout(() => typeAndSend(inlineBox, postEl, null), 450);
        return;
      }

      const cmtBtn = findCommentButton(postEl);
      if (!cmtBtn) {
        return resolve({ ok: false, reason: "Không tìm thấy nút Bình luận trên bài viết" });
      }
      cmtBtn.click();

      // Facebook có thể mở khung bình luận ngay trong bài HOẶC mở popup div[role="dialog"]
      let attempts = 0;
      const pollTimer = setInterval(() => {
        attempts++;
        const dlg = findVisibleCommentDialog();
        if (dlg) {
          const dlgBox = findCommentTextbox(dlg);
          if (dlgBox) {
            clearInterval(pollTimer);
            typeAndSend(dlgBox, dlg, dlg);
            return;
          }
        }
        const postBox = findCommentTextbox(postEl);
        if (postBox) {
          clearInterval(pollTimer);
          typeAndSend(postBox, postEl, null);
          return;
        }
        if (attempts >= 12) {
          clearInterval(pollTimer);
          resolve({ ok: false, reason: "Đã bấm Bình luận nhưng không hiện ô nhập (inline/dialog)" });
        }
      }, 300);
    });
  }

  function reportCommentResult(task, ok, errorMsg) {
    try {
      chrome.runtime.sendMessage(
        {
          type: "prophunter_comment_done",
          payload: {
            lead_id: task.lead_id,
            post_key: task.post_key || "",
            author: task.author || "",
            url: task.url || "",
            text: task.text,
            ok: !!ok,
            error: errorMsg || ""
          }
        },
        () => void chrome.runtime.lastError
      );
    } catch (e) {}
  }

  function getCommentTaskKey(task) {
    return (task && (task.task_id || task.post_key || task.url || task.lead_id)) || "";
  }

  function processCommentQueue() {
    if (platform !== "facebook" || commentProcessing || !commentQueue.length) return;

    const task = commentQueue.shift();
    const taskKey = getCommentTaskKey(task);
    if (!task || !taskKey || commentedIds.has(taskKey)) {
      if (commentQueue.length) processCommentQueue();
      return;
    }
    const postEl = findBuyerPostElForTask(task);
    if (!postEl) {
      console.warn("[PropHunter] Không tìm thấy khối bài viết trên trang để tự bình luận:", task.lead_id, task.author);
      reportCommentResult(task, false, "Không tìm thấy bài viết trên giao diện (có thể đã bị cuộn/tải lại)");
      if (commentQueue.length) processCommentQueue();
      return;
    }

    commentProcessing = true;
    updateBadge("ok", "Đang tự bình luận…");
    submitFbComment(postEl, task.text).then((res) => {
      commentProcessing = false;
      const ok = !!(res && res.ok);
      if (ok) {
        commentedIds.add(taskKey);
        if (commentedIds.size > 500) commentedIds.clear();
        reportCommentResult(task, true, "");
        updateBadge("ok", `Đã bình luận · Đọc: ${totalScannedPage}`);
      } else {
        const reason = (res && res.reason) || "Không rõ nguyên nhân";
        console.warn("[PropHunter] Tự bình luận thất bại:", task.lead_id, reason);
        reportCommentResult(task, false, reason);
      }
      if (commentQueue.length) setTimeout(processCommentQueue, 800);
    });
  }

  // ---------------- VÒNG QUÉT ----------------
  let lastFbGroupInfo = null;
  let sentFbGroupKey = "";
  function send(payload) {
    const hasItems = !!(payload && payload.items && payload.items.length);
    if (hasItems) pendingBatchSends++;
    try {
      if (lastFbGroupInfo && lastFbGroupInfo.group_name) {
        const gKey = `${lastFbGroupInfo.group_url}|${lastFbGroupInfo.group_name}`;
        if (gKey !== sentFbGroupKey) {
          payload = { ...payload, ...lastFbGroupInfo };
          sentFbGroupKey = gKey;
        }
      }
      chrome.runtime.sendMessage({ type: "prophunter_batch", payload }, (res) => {
        if (hasItems) pendingBatchSends = Math.max(0, pendingBatchSends - 1);
        if (chrome.runtime.lastError || !res || !res.ok) {
          lastBridgeOk = false;
          updateBadge("err", "Lỗi gửi về Bridge");
          return;
        }
        lastBridgeOk = true;
        totalSentPage += (payload.items || []).length;
        const tasks = (res.data && res.data.comment_tasks) || [];
        for (const t of tasks) {
          const tk = getCommentTaskKey(t);
          if (t && tk && !commentedIds.has(tk) && !commentQueue.some((q) => getCommentTaskKey(q) === tk)) {
            commentQueue.push(t);
          }
        }
        if (commentQueue.length) processCommentQueue();
        updateBadge("ok", `Đọc: ${totalScannedPage} · Gửi: ${totalSentPage}`);
      });
    } catch (e) {
      if (hasItems) pendingBatchSends = Math.max(0, pendingBatchSends - 1);
      lastBridgeOk = false;
      updateBadge("err", "Cần F5 lại tab");
    }
  }

  function loadKeywords() {
    try {
      chrome.runtime.sendMessage({ type: "prophunter_keywords" }, (res) => {
        if (chrome.runtime.lastError || !res || !res.keywords) return;
        PREFILTER = [...new Set([...PREFILTER, ...res.keywords.map(fold).filter((k) => k && !POST_IGNORE_PREFILTER.has(k))])];
      });
    } catch (e) {}
  }
  loadKeywords();

  function checkPaused(cb) {
    let done = false;
    const finish = (paused, offline) => {
      if (done) return;
      done = true;
      clearTimeout(guardTimer);
      cb(paused, offline);
    };
    const guardTimer = setTimeout(() => {
      lastBridgeOk = false;
      finish(false, true);
    }, 6000);
    try {
      chrome.runtime.sendMessage({ type: "prophunter_status" }, (res) => {
        if (chrome.runtime.lastError || !res) {
          lastBridgeOk = false;
          return finish(false, true);
        }
        lastBridgeOk = !res.offline;
        finish(!!res.paused, !!res.offline);
      });
    } catch (e) {
      lastBridgeOk = false;
      finish(false, true);
    }
  }

  function getScrollPos() {
    const docY = window.scrollY || (document.scrollingElement ? document.scrollingElement.scrollTop : 0) || 0;
    if (docY > 0) return docY;
    const main = document.querySelector('div[role="main"]');
    if (main && main.scrollTop > 0) return main.scrollTop;
    return docY;
  }

  function scrollPage(dy) {
    const before = getScrollPos();
    window.scrollBy(0, dy);
    if (document.scrollingElement && Math.abs(getScrollPos() - before) < 5) {
      document.scrollingElement.scrollTop += dy;
    }
    if (Math.abs(getScrollPos() - before) < 5) {
      const main = document.querySelector('div[role="main"]');
      if (main && main.scrollHeight > main.clientHeight + 50) {
        main.scrollTop += dy;
      }
    }
  }

  function scheduleNext(ms) {
    if (nextTimer) clearTimeout(nextTimer);
    nextTimer = setTimeout(() => runCycle(false), ms);
  }

  function runCycle(fromAlarm) {
    if (cycleRunning && Date.now() - lastCycleTs > 25000) {
      cycleRunning = false;
    }
    if (cycleRunning) return;
    if (fromAlarm && Date.now() - lastCycleTs < 7000) return;

    // Reset bộ đếm khi người dùng chuyển sang nhóm/trang khác trên Facebook SPA
    if (location.href !== lastUrl) {
      lastUrl = location.href;
      totalScannedPage = 0;
      totalScannedPosts = 0;
      stagnantCycles = 0;
      lastScrollY = -1;
      SAFE_FEED_URL = computeSafeFeedUrl();
    }

    const authIssue = detectAuthIssue();
    if (authIssue) {
      updateBadge("err", authIssue);
      maybeSendAuthAlert(authIssue);
      scheduleNext(30000);
      return;
    }

    if (platform === "facebook" && !isScannableFbUrl()) {
      updateBadge("wait", "Chờ vào nhóm / tìm kiếm FB");
      scheduleNext(10000);
      return;
    }

    cycleRunning = true;
    lastCycleTs = Date.now();

    checkPaused((paused, offline) => {
      try {
        if (paused) {
          updateBadge("pause", "Đang tạm dừng");
          scheduleNext(15000);
          return;
        }
        if (offline) {
          updateBadge("err", "Bridge Offline");
        }
        if (platform === "facebook") {
          if (!isFbPostUrl(location.href)) {
            SAFE_FEED_URL = ensureChronoGroupUrl(location.href);
          }
          if (commentProcessing) {
            scheduleNext(4000);
            return;
          }
          if (closeFbPopupIfAny()) {
            scheduleNext(2500);
            return;
          }
        }

        const curScrollY = getScrollPos();
        const r = platform === "facebook" ? scanFacebook() : platform === "threads" ? scanThreads() : platform === "instagram" ? scanInstagram() : { scanned: 0, scannedPosts: 0, items: [], expanded: 0 };
        totalScannedPage += r.scanned;
        totalScannedPosts += (r.scannedPosts || 0);
        const hasFbPostCandidates = r.items.some((it) => it && it.platform === "facebook" && it.source_type === "post");
        if (r.scanned || r.items.length) send({ scanned: r.scanned, items: r.items });

        if (!offline) {
          const info = totalScannedPage === 0 && lastDiag
            ? `Đọc: 0 (${lastDiag})`
            : `Đọc: ${totalScannedPage} · Gửi: ${totalSentPage}`;
          updateBadge(lastBridgeOk ? "ok" : "err", lastBridgeOk ? info : "Lỗi Bridge");
        }

        // Nếu vừa bấm "Xem thêm" trên bài dài -> chờ 1.5-2.2s đọc luôn bài vừa mở rồi mới cuộn tiếp
        if (r.expanded > 0 && expandWaitRetries < 2) {
          expandWaitRetries++;
          scheduleNext(rnd(1500, 2200));
          return;
        }
        expandWaitRetries = 0;

        if (r.scanned === 0 && lastScrollY >= 0 && Math.abs(curScrollY - lastScrollY) < 20) {
          stagnantCycles++;
        } else {
          stagnantCycles = 0;
        }
        lastScrollY = curScrollY;

        // Giữ nguyên màn hình chờ Bridge trả lệnh tự comment cho bài vừa gửi để không bị mất DOM
        if (hasFbPostCandidates || commentProcessing || commentQueue.length || pendingBatchSends > 0) {
          processCommentQueue();
          scheduleNext(5000);
          return;
        }

        // Quay vòng gọn 25-30 bài mới nhất đầu nhóm hoặc tự giải cứu nếu đứng cuộn
        if (totalScannedPosts >= MAX_POSTS_PER_CYCLE || totalScannedPage >= MAX_ITEMS_SCANNED_PAGE || stagnantCycles >= 5) {
          reloadFeed();
          return;
        }
        processCommentQueue();
        scrollPage(Math.round(rnd(420, 780)));
        const pause = Math.random() < 0.15 ? rnd(18000, 30000) : rnd(8000, 16000);
        scheduleNext(pause);
      } catch (e) {
        console.warn("[PropHunter] Lỗi vòng quét:", e);
        updateBadge("err", "Lỗi quét (xem Console)");
        scheduleNext(12000);
      } finally {
        cycleRunning = false;
      }
    });
  }

  // Nhận tín hiệu đánh thức định kỳ từ background.js để vượt giới hạn bóp tốc độ tab nền của Edge/Chrome
  try {
    chrome.runtime.onMessage.addListener((msg) => {
      if (msg && msg.type === "prophunter_tick") {
        runCycle(true);
      }
    });
  } catch (e) {}

  updateBadge("wait", "Đang khởi động…");
  scheduleNext(rnd(2500, 5000));
  // Tải lại đầu nhóm mỗi 5-8 phút để bắt bài viết & bình luận mới nhất (không reload giữa chừng khi đang comment)
  function schedulePeriodicReload(delayMs) {
    setTimeout(() => {
      if (platform === "facebook" && !isScannableFbUrl()) return;
      if (commentProcessing || commentQueue.length || pendingBatchSends > 0) {
        schedulePeriodicReload(15000);
        return;
      }
      checkPaused((p) => {
        if (!p && !commentProcessing && !commentQueue.length && pendingBatchSends === 0) {
          reloadFeed();
        } else {
          schedulePeriodicReload(30000);
        }
      });
    }, delayMs);
  }
  schedulePeriodicReload(rnd(5, 8) * 60 * 1000);
})();
