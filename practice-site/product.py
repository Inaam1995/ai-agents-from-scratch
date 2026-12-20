"""Oak & Wick's own product page for one lamp, for episode 21: one page, seen three ways.

/product/          the page as an ordinary web page, with headings, a form and buttons
/product-canvas/   the same page drawn on a canvas, as some web apps draw everything: a person sees
                   the same picture, and the page's outline holds nothing but the canvas
/product-long/     the same page with all 21 of its reviews, to see what that does to the outline
"""

LAMP = {
    "name": "Brass desk lamp", "price": "£38.00", "rating": "4.6 out of 5, 21 reviews",
    "colours": ["Brass", "Black"], "delivery": "Standard delivery £3.95, in 3 to 5 working days",
    "about": "A desk lamp with a weighted base and an arm that bends where you need it. It takes one E27 bulb, not included.",
    "reviews": [
        ("Dana", "Arrived late, but it is lovely and very steady on the desk."),
        ("Kofi", "The arm holds its place. I bought a second one for the hall."),
        ("Mei", "Smaller than I thought from the photo, so check the size first."),
    ],
    # The other eighteen of the 21, shown only on the long page. Made up, like the shop.
    "more_reviews": [
        ("Oscar", "Bought it for my study and use it every evening."), ("Rosa", "The brass is warmer in colour than the photo."),
        ("Hugo", "Easy to put together, about ten minutes."), ("Elena", "The base is heavy, which I like."),
        ("Tom", "The switch is on the cable, not the lamp."), ("Isla", "Good light for reading, with a warm bulb."),
        ("Leila", "Packed well, nothing loose in the box."), ("Finn", "The arm squeaked a little at first."),
        ("Zara", "Looks expensive for the price."), ("Amara", "I would like a longer cable."),
        ("Ben", "My second one from this shop."), ("Grace", "The shade gets warm with a strong bulb."),
        ("Lena", "Fits on a small desk without trouble."), ("Ravi", "Delivery was quicker than promised."),
        ("Sofia", "Returned the first for a scratch, the new one is fine."), ("Omar", "Nice to have a lamp that is not plastic."),
        ("Yuki", "The black one would suit my room better."), ("Noor", "Steady, bright and simple."),
    ],
}

STYLE = """
.shop{display:flex;gap:28px;align-items:center;font-weight:700}
.shop nav{display:flex;gap:18px;font-weight:400}
.item{display:grid;grid-template-columns:300px 1fr;gap:34px;max-width:980px;margin:26px auto;background:#fff;border-radius:10px;padding:26px 34px}
.price{font-size:26px;font-weight:700;margin:6px 0}
fieldset{border:0;padding:0;margin:12px 0}
fieldset label{display:inline-flex;align-items:center;gap:8px;margin-right:22px;font-weight:400}
input[type=radio]{width:auto}
legend{font-weight:600}
.qty{width:70px}
.ghost{background:#fff;color:#109388;border:2px solid #109388;margin-left:12px}
.reviews{max-width:980px;margin:0 auto 40px;background:#fff;border-radius:10px;padding:18px 34px}
"""

# The lamp, drawn: a base, an arm in two parts and a shade.
PICTURE = """<svg role="img" aria-label="A brass desk lamp" width="300" height="300" viewBox="0 0 300 300">
<rect width="300" height="300" rx="14" fill="#f4f1ea"/><rect x="70" y="250" width="160" height="18" rx="9" fill="#b08a3e"/>
<path d="M150 250 L110 150 L190 80" stroke="#b08a3e" stroke-width="12" fill="none" stroke-linecap="round"/>
<path d="M170 60 L240 90 L215 130 Z" fill="#b08a3e"/></svg>"""


# The canvas page answers clicks and keys, as a canvas app does, without changing how it first looks:
# a colour is marked (•) when its words are clicked, the quantity takes digits once it is clicked, and
# "Add to cart" adds that many in the header. Every click on the canvas is kept in window.clicks with
# the painted thing it hit, and every key in window.keys, so a program can see what landed where (W13).
CLICKS = """
const line='Colour:  ( ) Brass   ( ) Black', y3=60+46*3, y4=60+46*4, spots={};
c.font='18px system-ui';
for (const name of ['Brass','Black']) {const at=line.indexOf('( ) '+name); spots[name]=[360+c.measureText(line.slice(0,at)).width,y3-20,c.measureText('( ) '+name).width,26];}
const qx=360+c.measureText('Quantity:  ').width;
spots['Quantity']=[qx-6,y4-20,c.measureText('1').width+12,26]; spots['Add to cart']=[360,270,130,40]; spots['Save for later']=[505,270,150,40];
window.clicks=[]; window.keys=[]; let cart=0, qty='1', editing=false, fresh=false;
function paintQty() {
  c.fillStyle='#fff';c.fillRect(358,y4-22,300,30);c.fillStyle='#1e293a';c.font='18px system-ui';c.fillText('Quantity:  '+qty,360,y4);
  if (editing) {c.strokeStyle='#109388';c.lineWidth=2;c.strokeRect(qx-6,y4-20,Math.max(c.measureText(qty).width,10)+12,26);}
}
c.canvas.addEventListener('click',(e)=>{
  const r=c.canvas.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
  const hit=Object.keys(spots).find((name)=>{const [a,b,w,h]=spots[name]; return x>=a&&x<=a+w&&y>=b&&y<=b+h;})||null;
  window.clicks.push({x:Math.round(x),y:Math.round(y),hit});
  if (hit==='Brass'||hit==='Black') {c.fillStyle='#fff';c.fillRect(358,y3-21,600,28);c.fillStyle='#1e293a';c.font='18px system-ui';c.fillText(line.replace('( ) '+hit,'(•) '+hit),360,y3);}
  if (hit==='Add to cart' && Number(qty)>0) {cart+=Number(qty); document.querySelector('nav a:last-child').textContent='Cart ('+cart+')';}
  if (editing!==(hit==='Quantity')) {editing=hit==='Quantity'; fresh=editing; paintQty();}
});
document.addEventListener('keydown',(e)=>{
  window.keys.push(e.key);
  if (!editing) return;
  if (/^[0-9]$/.test(e.key)) {qty=(fresh?e.key:qty+e.key).slice(0,2); fresh=false;}
  else if (e.key==='Backspace') {qty=qty.slice(0,-1); fresh=false;}
  paintQty();
});"""


def product_page(canvas=False, long=False, extra=""):
    """The page's title and body. The canvas version paints the same things with a script. `extra` is one more review's HTML."""
    lamp = LAMP
    header = "<header class='shop'><h1>Oak &amp; Wick</h1><nav><a href='#'>Lamps</a><a href='#'>Clocks</a><a href='#'>Frames</a><a href='#'>Cart (0)</a></nav></header>"
    if canvas:
        lines = [lamp["name"], lamp["price"], lamp["rating"], "Colour:  ( ) Brass   ( ) Black", "Quantity:  1", "", lamp["delivery"]]
        script = "const c=document.querySelector('canvas').getContext('2d');c.fillStyle='#fff';c.fillRect(0,0,980,420);c.fillStyle='#1e293a';" + "".join(
            f"c.font='{'bold 28px' if n == 0 else '18px'} system-ui';c.fillText({line!r},360,{60 + 46 * n});" for n, line in enumerate(lines)
        ) + (
            # the two buttons, painted: a filled one and an outlined one, as on the ordinary page
            "c.fillStyle='#109388';c.fillRect(360,270,130,40);c.fillStyle='#fff';c.fillText('Add to cart',380,296);"
            "c.strokeStyle='#109388';c.lineWidth=2;c.strokeRect(505,270,150,40);c.fillStyle='#109388';c.fillText('Save for later',522,296);"
            "c.fillStyle='#b08a3e';c.fillRect(70,330,160,18);c.fillRect(140,150,12,180);c.fillRect(150,110,90,40);"
        ) + CLICKS
        body = f"{header}<main style='max-width:980px'><canvas width='980' height='420'></canvas></main><script>{script}</script>"
        return f"{lamp['name']} · Oak & Wick", f"<style>{STYLE}</style>{body}"
    colours = "".join(f"<label><input type='radio' name='colour' value='{name}'{' checked' if n == 0 else ''}> {name}</label>" for n, name in enumerate(lamp["colours"]))
    reviews = "".join(f"<article><h4>{who}</h4><p>{words}</p></article>" for who, words in lamp["reviews"] + (lamp["more_reviews"] if long else [])) + extra
    body = f"""{header}
<div class="item">
  {PICTURE}
  <div>
    <h2>{lamp['name']}</h2>
    <p class="price">{lamp['price']}</p>
    <p>{lamp['rating']}</p>
    <p>{lamp['about']}</p>
    <form>
      <fieldset><legend>Colour</legend>{colours}</fieldset>
      <label for="qty">Quantity</label><input id="qty" class="qty" type="number" min="1" value="1">
      <div><button type="button">Add to cart</button><button type="button" class="ghost">Save for later</button></div>
    </form>
    <p class="hint">{lamp['delivery']}</p>
  </div>
</div>
<section class="reviews"><h3>Reviews</h3>{reviews}</section>"""
    return f"{lamp['name']} · Oak & Wick", f"<style>{STYLE}</style>{body}"
