import { BookOpen, MapPin, Truck } from 'lucide-react';

export function LibraryHero() {
  return (
    <section className="library-hero" aria-labelledby="hero-heading">
      <div className="hero-copy">
        <div className="hero-eyebrow"><span /> The neighborhood library</div>
        <h1 id="hero-heading">Books at your doorstep, <em>from libraries near you.</em></h1>
        <p>Discover your next read, rent from a local library, and have it delivered to your door.</p>
        <div className="hero-features" aria-label="How PUSTAK works">
          <span><MapPin size={15} /> Nearby libraries</span>
          <span><BookOpen size={15} /> Easy rentals</span>
          <span><Truck size={15} /> Doorstep delivery</span>
        </div>
      </div>
      <div className="hero-art" aria-hidden="true">
        <svg viewBox="0 0 460 270" fill="none" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <pattern id="paper-lines" width="6" height="5" patternUnits="userSpaceOnUse">
              <path d="M0 4.5H6" stroke="#a58e68" strokeWidth=".7" opacity=".55" />
            </pattern>
            <pattern id="art-dots" width="9" height="9" patternUnits="userSpaceOnUse">
              <circle cx="2" cy="2" r="1" fill="#72947d" opacity=".4" />
            </pattern>
          </defs>
          <circle cx="258" cy="126" r="108" fill="#d6e3ce" />
          <circle cx="258" cy="126" r="99" stroke="#91ab92" strokeDasharray="2 5" />
          <path d="M62 211C84 160 108 110 149 71L178 98 114 222Z" fill="url(#art-dots)" />
          <path d="M363 61l3 9 9 3-9 3-3 9-3-9-9-3 9-3 3-9Z" fill="#b75b38" />
          <path d="M111 64l2 6 6 2-6 2-2 6-2-6-6-2 6-2 2-6Z" fill="#b78b43" />
          <ellipse cx="241" cy="239" rx="175" ry="12" fill="#8aa187" opacity=".25" />
          <path d="M82 230H405" stroke="#355d47" strokeWidth="3" strokeLinecap="round" />
          <path d="M115 204h220c9 0 15 6 15 13s-6 13-15 13H115c-12 0-17-7-17-13s5-13 17-13Z" fill="#345c48" stroke="#264937" strokeWidth="2" />
          <path d="M118 209h213c-4 5-4 12 0 17H118c-8 0-12-4-12-9s4-8 12-8Z" fill="#f0dfba" />
          <path d="M118 209h213c-4 5-4 12 0 17H118c-8 0-12-4-12-9s4-8 12-8Z" fill="url(#paper-lines)" />
          <path d="M132 177h207c8 0 13 6 13 13s-5 13-13 13H132c-10 0-15-5-15-13s5-13 15-13Z" fill="#b7613d" stroke="#864529" strokeWidth="2" />
          <path d="M137 182h193c-3 5-3 11 0 16H137c-7 0-11-3-11-8s4-8 11-8Z" fill="#f7e9ca" />
          <path d="M137 182h193c-3 5-3 11 0 16H137c-7 0-11-3-11-8s4-8 11-8Z" fill="url(#paper-lines)" />
          <g transform="rotate(-12 150 175)">
            <rect x="119" y="86" width="31" height="91" rx="3" fill="#d0a653" stroke="#896b32" strokeWidth="2" />
            <path d="M124 95h21m-21 7h21m-21 62h21m-21 6h21" stroke="#896b32" strokeWidth="1.5" />
            <path d="M134 116v32" stroke="#a37b36" strokeWidth="2" />
          </g>
          <rect x="150" y="56" width="44" height="121" rx="3" fill="#426d53" stroke="#284d36" strokeWidth="2" />
          <path d="M157 66h30m-30 5h30m-30 94h30m-30 5h30" stroke="#d7d8a4" strokeWidth="1.5" />
          <path d="M171 89c-10 8-10 16 0 25 10-9 10-17 0-25Zm0 6v14" stroke="#c3c992" strokeWidth="1.5" />
          <rect x="196" y="42" width="51" height="135" rx="3" fill="#a95336" stroke="#783b28" strokeWidth="2" />
          <path d="M203 53h37m-37 5h37m-37 106h37m-37 5h37" stroke="#edc69b" strokeWidth="1.5" />
          <path d="M209 78h25v37h-25z" stroke="#e7b787" strokeWidth="1.5" />
          <path d="M215 88h13m-13 5h13m-10 5h7" stroke="#e7b787" strokeWidth="1.5" />
          <g transform="rotate(10 270 177)">
            <rect x="251" y="68" width="42" height="109" rx="3" fill="#e0c58d" stroke="#937746" strokeWidth="2" />
            <path d="M258 78h28m-28 6h28m-28 80h28m-28 5h28" stroke="#9f8050" strokeWidth="1.5" />
            <path d="M272 102v38m-6-30 6 6 6-6" stroke="#a78a55" strokeWidth="1.5" />
          </g>
          <rect x="301" y="94" width="35" height="83" rx="3" fill="#587b77" stroke="#345652" strokeWidth="2" />
          <path d="M307 103h23m-23 5h23m-23 57h23m-23 5h23" stroke="#c2d1bc" strokeWidth="1.5" />
          <path d="M313 119h11v23h-11z" stroke="#c2d1bc" strokeWidth="1.5" />
          <path d="M356 196c4-18 15-28 30-34-1 17-12 29-30 34Zm-1 13c-2-18-11-29-25-36 0 16 8 28 25 36Z" fill="#688b65" stroke="#42664a" strokeWidth="1.5" />
          <path d="M354 216c1-22 11-37 25-47m-24 40c-3-14-11-25-20-31" stroke="#42664a" strokeWidth="2" />
          <path d="M344 210h24l-4 20h-16l-4-20Z" fill="#bd7049" stroke="#895236" strokeWidth="1.5" />
          <path d="M342 208h28v5h-28z" fill="#d18b60" stroke="#895236" strokeWidth="1.5" />
        </svg>
      </div>
    </section>
  );
}
