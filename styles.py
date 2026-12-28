"""Toàn bộ CSS. Khung điện thoại được định vị qua lớp st-key-<key> mà Streamlit sinh ra."""

CSS = """
<style>
:root{--red:#E4002B;--red-soft:#FDE8EC;--ink:#1D1D22;--mute:#6E6E78;--line:#E9E8EC;--bg:#F4F4F6;
--green:#0E9F4F;--green-soft:#E3F6EA;--amber:#B86E00;--amber-soft:#FFF3DC;--blue:#1F6FD1;--blue-soft:#E7F0FC;}
.block-container{padding-top:1.6rem;padding-bottom:1.6rem;max-width:1320px}
[data-testid="stHeader"]{display:none}
.ms{font-family:'Material Symbols Rounded';font-weight:400;font-style:normal;line-height:1;display:inline-block;
white-space:nowrap;direction:ltr;font-feature-settings:'liga';-webkit-font-smoothing:antialiased;vertical-align:middle}

/* ---------- Khung điện thoại ---------- */
.st-key-phone{width:390px!important;max-width:100%;margin:0 auto;background:var(--bg);border-radius:38px;
border:1px solid #DEDCE2;box-shadow:0 0 0 7px #fff,0 0 0 8px #DEDCE2,0 24px 50px -18px rgba(90,20,40,.35);
overflow:hidden;gap:0!important;position:relative}
.st-key-phone [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.5rem}
.st-key-phone [data-testid="stColumn"]{min-width:0!important}
.st-key-phone [data-testid="stHtml"]{width:100%}
[class*="st-key-scr_"]{padding:0 14px 18px;gap:.65rem!important;scrollbar-width:thin}
.st-key-scr_home,.st-key-scr_guard,.st-key-scr_history,.st-key-scr_profile{padding-bottom:104px}
.st-key-scr_qr{background:#17171B}
.st-key-scr_result{background:linear-gradient(#DDF5E6,var(--bg) 240px)}
.st-key-scr_hold{background:linear-gradient(#FBDDE2,var(--bg) 240px)}
.status{display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:700;padding:12px 10px 2px}
.status .tag{background:#3A3A40;color:#fff;border-radius:20px;font-size:9px;letter-spacing:.6px;padding:3px 10px}
.status .ms{font-size:15px}
.dark,.dark *{color:#fff}

/* nút trong điện thoại */
.st-key-phone button{border-radius:14px;min-height:40px}
.st-key-phone button p{font-size:13px;line-height:1.25}
.st-key-phone button[kind="primary"]{background:#1B1B1F;border-color:#1B1B1F;color:#fff;border-radius:26px;min-height:48px}
.st-key-phone button[kind="primary"]:hover{background:#000;border-color:#000}
.st-key-phone button[kind="primary"] p{font-weight:700;font-size:14px}
.st-key-phone button:focus-visible{outline:3px solid #8FB8F0;outline-offset:2px}
[class*="st-key-back_"] button{border:0;background:transparent;padding:0;min-height:36px}
.st-key-phone [data-testid="stWidgetLabel"] p{font-size:12px;color:var(--mute)}

/* lưới dịch vụ trang chủ */
[class*="st-key-tile_"] button{border:0!important;background:transparent!important;padding:2px 0;min-height:78px;width:100%;color:var(--ink)!important}
[class*="st-key-tile_"] button>div,[class*="st-key-tile_"] button>div>span,[class*="st-key-tile_"] button>span{display:flex;flex-direction:column;align-items:center;gap:6px}
[class*="st-key-tile_"] button p{font-size:11px;font-weight:600;white-space:normal;text-align:center}
[class*="st-key-tile_"] [data-testid="stIconMaterial"]{width:44px;min-width:44px;height:44px;border-radius:14px;display:flex;align-items:center;justify-content:center;color:#fff!important;font-size:25px;background:#E8314F}
[class*="st-key-tile_g_"] [data-testid="stIconMaterial"]{background:#3FA45B}
[class*="st-key-tile_y_"] [data-testid="stIconMaterial"]{background:#EDAE12}
[class*="st-key-tile_n_"] [data-testid="stIconMaterial"]{background:#A9A9B2}

.st-key-phone [data-testid="stElementToolbar"]{display:none}

/* thanh điều hướng đỏ */
.st-key-nav{position:absolute!important;left:9px;right:9px;bottom:12px;width:auto!important;background:#EA0A33;border-radius:32px;
padding:4px 6px;z-index:20;box-shadow:0 10px 22px -8px rgba(228,0,43,.7)}
.st-key-nav [data-testid="stHorizontalBlock"]{gap:0;align-items:center}
.st-key-nav button{border:0!important;background:transparent!important;color:#fff!important;padding:2px 0;min-height:54px;width:100%}
.st-key-nav button>div,.st-key-nav button>div>span,.st-key-nav button>span{display:flex;flex-direction:column;align-items:center;gap:3px}
.st-key-nav button p{font-size:9.5px;white-space:nowrap}
.st-key-nav [data-testid="stIconMaterial"]{font-size:24px;color:inherit!important}
.st-key-nav_qr button{background:#fff!important;border-radius:17px!important;min-height:52px;color:var(--red)!important;width:54px!important;margin:0 auto}
.st-key-nav_qr [data-testid="stIconMaterial"]{font-size:32px}
.st-key-nav_qr{align-items:center}

/* thành phần HTML */
.title{font-weight:700;font-size:15px;text-align:center;padding-top:8px}
.hero{margin:0 -14px;padding:6px 16px 14px;background:linear-gradient(#A79F8B,#D9C48F 45%,#F6E7CF 80%,var(--bg))}
.hello{color:#fff;font-weight:700;font-size:15px;text-shadow:0 1px 2px #0005}
.hello small{display:block;font-weight:500;font-size:11.5px}
.banner{margin-top:12px;background:linear-gradient(100deg,#C5001F,#F0435E);color:#fff;border-radius:18px;padding:15px 16px;display:flex;gap:12px;align-items:center;box-shadow:0 8px 18px -10px #a00}
.banner .ms{font-size:42px;color:#FFE1A3}.banner b{font-size:16px;line-height:1.25;display:block}.banner span.s{font-size:12px}
.card{background:#fff;border-radius:16px;padding:13px 14px;color:var(--ink);font-size:13px}
.card+.card{margin-top:10px}.lead{font-size:34px;color:var(--red)}
.card h4{margin:0 0 8px;padding:0;font-size:14px;font-weight:700}
.row{display:flex;justify-content:space-between;gap:14px;padding:8px 0;border-bottom:1px solid var(--line);font-size:12.5px}
.row:last-child{border-bottom:0}.row span{color:var(--mute);flex-shrink:0}.row b{text-align:right;font-weight:650;overflow-wrap:anywhere}
.bal{display:flex;justify-content:space-between;align-items:baseline}.bal b{font-size:20px;font-variant-numeric:tabular-nums}
.muted{color:var(--mute);font-size:12px}
.big{font-size:29px;font-weight:800;text-align:center;font-variant-numeric:tabular-nums;line-height:1.2}
.center{text-align:center}
.seal{width:70px;height:70px;border-radius:50%;margin:14px auto 12px;display:flex;align-items:center;justify-content:center;color:#fff;background:var(--green);box-shadow:0 0 0 9px #0e9f4f26}
.seal .ms{font-size:42px}.seal.r{background:#D21F3C;box-shadow:0 0 0 9px #d21f3c26}
.pill{display:inline-flex;gap:4px;align-items:center;border-radius:20px;padding:3px 9px;font-size:11px;font-weight:700;white-space:nowrap}
.pill .ms{font-size:14px}
.p-Normal{background:var(--green-soft);color:#08713A}.p-Warning_Budget{background:var(--blue-soft);color:#1457AB}
.p-Alert_Anomaly{background:var(--amber-soft);color:#8A5200}.p-Critical_Block{background:var(--red-soft);color:#B00020}
.note{border-radius:14px;padding:11px 13px;font-size:12.5px;line-height:1.5;display:flex;gap:9px;color:var(--ink)}
.note .ms{font-size:20px;flex-shrink:0}
.n-red{background:var(--red-soft)}.n-red .ms{color:#B00020}.n-amber{background:var(--amber-soft)}.n-amber .ms{color:#8A5200}
.n-blue{background:var(--blue-soft)}.n-blue .ms{color:#1457AB}.n-green{background:var(--green-soft)}.n-green .ms{color:#08713A}
.meter{position:relative;height:12px;border-radius:7px;background:#E6E5EA;margin:12px 0 21px}
.meter i{position:absolute;left:0;top:0;bottom:0;border-radius:7px}
.meter u{position:absolute;top:-3px;bottom:-3px;width:2px;background:#1D1D22;text-decoration:none}
.meter em{position:absolute;top:17px;font-style:normal;font-size:10.5px;color:var(--mute);transform:translateX(-50%);white-space:nowrap}
.cat{margin-top:9px;font-size:12.5px}.cat div.l{display:flex;justify-content:space-between}
.cat div.b{height:7px;border-radius:4px;background:#ECEBEF;margin-top:4px;overflow:hidden}.cat div.b i{display:block;height:100%;background:#2A78D6;border-radius:4px}
.otp{display:flex;gap:7px;justify-content:center;margin:8px 0}
.otp span{width:40px;height:46px;border:1px solid #D7D5DC;border-radius:10px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:20px;background:#fff;color:var(--ink)}
.otp span.on{border:2px solid var(--red)}
.st-key-keypad{background:#E9E8EC;border-radius:16px;padding:8px;gap:.4rem!important}
.st-key-keypad button{background:#fff;border:0;width:100%;min-height:42px}.st-key-keypad button p{font-size:17px;font-weight:700}
.st-key-keypad [data-testid="stHorizontalBlock"]{gap:.4rem}
.viewer{width:230px;margin:10px auto;padding:20px;border-radius:26px;background:
linear-gradient(#fff,#fff) 0 0/36px 3px,linear-gradient(#fff,#fff) 0 0/3px 36px,linear-gradient(#fff,#fff) 100% 0/36px 3px,linear-gradient(#fff,#fff) 100% 0/3px 36px,
linear-gradient(#fff,#fff) 0 100%/36px 3px,linear-gradient(#fff,#fff) 0 100%/3px 36px,linear-gradient(#fff,#fff) 100% 100%/36px 3px,linear-gradient(#fff,#fff) 100% 100%/3px 36px;background-repeat:no-repeat;border-radius:0}
.viewer div{background:#fff;border-radius:12px;padding:10px;text-align:center;font-size:10px;font-weight:700;color:#C00025}
.viewer img{width:100%;display:block;margin:5px 0}
.st-key-scr_qr [data-testid="stWidgetLabel"] p{color:#D5D5DB}
.st-key-scr_qr button[kind="primary"]{background:var(--red);border-color:var(--red)}
.st-key-scr_qr [class*="st-key-back_"] button,.st-key-scr_qr .title{color:#fff}
[class*="st-key-chart_"]{background:#fff;border-radius:16px;padding:13px 10px 6px;gap:.3rem!important;font-size:14px;color:var(--ink)}
.bars{display:flex;align-items:flex-end;gap:7px;padding:8px 2px 10px}
.bars .c{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;font-size:12px}
.bars .c b{font-size:11.5px;margin-bottom:4px;font-variant-numeric:tabular-nums}
.bars .c i{width:100%;max-width:44px;min-height:2px;background:#F3B3BF;border-radius:6px 6px 0 0}.bars .now i{background:var(--red)}
.bars .c span{border-top:1px solid var(--line);width:100%;text-align:center;padding-top:5px;white-space:nowrap}
.bars .c small{display:block;color:var(--mute);font-size:10px}.bars .now span{font-weight:700}
details.tx{background:#fff;border-radius:14px;padding:10px 12px;margin-bottom:7px;font-size:12.5px;color:var(--ink)}
details.tx summary{list-style:none;cursor:pointer;display:flex;gap:10px;align-items:center}
details.tx summary::-webkit-details-marker{display:none}
details.tx .ic{width:34px;height:34px;border-radius:11px;background:var(--red-soft);color:var(--red);display:flex;align-items:center;justify-content:center;flex-shrink:0}
details.tx .ic .ms{font-size:20px}details.tx .m{flex:1;min-width:0}details.tx .m small{color:var(--mute);display:block;font-size:11px}
details.tx .a{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}details.tx .x{margin-top:9px;border-top:1px solid var(--line)}

/* ---------- Bảng điều khiển ---------- */
.rule{display:flex;gap:12px;align-items:center;border:1px solid var(--line);background:#fff;border-radius:12px;padding:10px 14px;margin-bottom:7px;font-size:14px;color:var(--ink)}
.rule .ms{font-size:22px;color:#A2A1AA}.rule .g{flex:1}.rule small{color:var(--mute);display:block;font-size:12.5px}
.rule.hit{border:2px solid var(--ink)}.rule.hit .ms.i{color:var(--ink)}.rule.skip{opacity:.55}
.metric{background:#fff;border:1px solid var(--line);border-radius:14px;padding:13px 15px;color:var(--ink);height:100%}
.metric small{color:var(--mute);font-size:12.5px;display:block}.metric b{font-size:25px;font-variant-numeric:tabular-nums}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:6px}

/* Mở trên điện thoại thật: bỏ khung, tràn toàn màn hình */
@media (max-width:640px){
.block-container{padding:0!important}
.st-key-phone{width:100%!important;border:0;border-radius:0;box-shadow:none}
.st-key-nav{position:fixed!important;bottom:calc(10px + env(safe-area-inset-bottom))}
.st-key-phone [data-testid="stLayoutWrapper"]:has(>[class*="st-key-scr_"]),[class*="st-key-scr_"]{height:100dvh!important;min-height:0!important;max-height:none!important;flex:0 0 100dvh!important}
}
</style>
"""
