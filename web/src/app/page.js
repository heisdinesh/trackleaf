import Image from "next/image";
import Link from "next/link";
import "./landing.css";

export const metadata = {
	title: "TrackLeaf: know when and where to sell your harvest",
	description:
		"TrackLeaf forecasts mandi prices 7 and 30 days ahead, tells farmers and FPOs whether to sell today, hold, or move to a better mandi, and checks shelf life with an on-site sensor.",
};

const STATS = [
	{ value: "842", label: "market price feeds tracked daily" },
	{ value: "+₹101/q", label: "average gain vs selling at the main mandi" },
	{ value: "81%", label: "of decisions picked the best option" },
	{ value: "6", label: "Indian languages supported" },
];

const PARTNERS = ["Agmarknet", "data.gov.in", "Open-Meteo", "CEDA · Ashoka University", "OpenStreetMap"];

const FEATURES = [
	{
		icon: "📈",
		image: "/images/product-forecast.jpg",
		alt: "Price forecast chart with expected range",
		fit: "cover",
		focus: "40% 55%",
		title: "7- and 30-day price forecasts",
		body: "Smart forecasts show the likely price and a range for every mandi, not just today's quote.",
	},
	{
		icon: "🧭",
		image: "/images/product-decision.jpg",
		alt: "Farmers reviewing advice on a tablet in a wheat field",
		fit: "cover",
		focus: "45% 45%",
		title: "Sell, hold or move",
		body: "One clear answer for your crop and quantity, comparing every mandi in your district after spoilage.",
	},
	{
		icon: "🌡️",
		image: "/images/storage-banana.jpg",
		alt: "Bananas stored in a cold room with cooling units",
		fit: "cover",
		focus: "50% 50%",
		title: "On-site shelf-life sensor",
		body: "A low-cost storage sensor tracks temperature, humidity and ripening gases to tell you how long your produce will keep.",
	},
	{
		icon: "⚖️",
		image: "/images/product-risk.jpg",
		alt: "Risk gauge from low to high",
		fit: "contain",
		focus: "50% 50%",
		title: "Risk shown upfront",
		body: "Every recommendation shows its chance of being wrong and what that would cost, so there are no surprises.",
	},
	{
		icon: "🗣️",
		image: "/images/product-languages.jpg",
		alt: "Letters from many Indian scripts",
		fit: "contain",
		focus: "50% 50%",
		title: "Speaks your language",
		body: "English, हिन्दी, ಕನ್ನಡ, తెలుగు, தமிழ், मराठी. Every label, sentence and warning, in plain words.",
	},
	{
		icon: "🔒",
		image: "/images/product-location.jpg",
		alt: "Map with a location pin",
		fit: "cover",
		focus: "50% 40%",
		title: "Private by design",
		body: "Location is rounded to about 1 km and stays on the phone. Sensor data stays on your premises.",
	},
];

const SOLUTIONS = [
	{
		id: "farmers",
		image: "/images/solution-farmers.jpg",
		alt: "Farmer holding freshly harvested onions in a green field",
		focus: "70% 40%",
		icon: "👨‍🌾",
		title: "Farmers",
		body: "Get a clear sell-today, hold or move answer for your harvest, with the rupees you can expect.",
		points: ["Advice in your language", "Works from your phone's location", "Know if your crop will keep"],
	},
	{
		id: "fpos",
		image: "/images/solution-fpos.jpg",
		alt: "Three farmers standing together beside sacks of produce",
		focus: "25% 40%",
		icon: "🤝",
		title: "FPOs & farmer groups",
		body: "Plan collective sales across mandis and time them to the market for every member.",
		points: ["District-wide mandi comparison", "7- and 30-day outlook", "Shared storage monitoring"],
	},
	{
		id: "traders",
		image: "/images/solution-traders.jpg",
		alt: "A busy vegetable mandi with traders and farmers",
		focus: "50% 50%",
		icon: "🚚",
		title: "Traders & aggregators",
		body: "See where prices are heading across mandis and spot the markets worth the trip.",
		points: ["Multi-mandi forecasts", "Flags unreliable quotes", "Crop-by-crop outlook"],
	},
	{
		id: "warehouses",
		image: "/images/solution-warehouses.jpg",
		alt: "Cold storage warehouse with crates of vegetables and forklifts",
		focus: "50% 60%",
		icon: "🏬",
		title: "Warehouses & cold rooms",
		body: "Monitor storage conditions continuously and act before produce spoils.",
		points: ["Temperature, humidity & gas", "Remaining shelf-life estimate", "Works without internet"],
	},
];

// NOTE: placeholder quotes. Replace with real customer testimonials (with permission).
const TESTIMONIALS = [
	{
		quote: "Earlier I sold at whatever price the nearest mandi gave. Now I check TrackLeaf first. Last season it told me to take my tomatoes to a mandi 30 km away, and it was worth the trip.",
		name: "Tomato grower",
		place: "Kolar, Karnataka",
		initials: "TG",
	},
	{
		quote: "For our FPO the 7-day outlook is the most useful part. We plan collective sales with it, and members trust the advice because it shows the risk honestly.",
		name: "FPO coordinator",
		place: "Nashik, Maharashtra",
		initials: "FC",
	},
	{
		quote: "The storage sensor tells us how many days our onion stock has left. We no longer guess when to release it.",
		name: "Warehouse operator",
		place: "Agra, Uttar Pradesh",
		initials: "WO",
	},
];

const FAQS = [
	{
		q: "Which crops and regions does TrackLeaf cover?",
		a: "Today: tomato, onion, potato, banana and mango across Karnataka, Maharashtra, Rajasthan and Uttar Pradesh. More crops and states are on the way.",
	},
	{
		q: "How accurate are the price forecasts?",
		a: "We tested TrackLeaf on months it had never seen. Its 7-day price forecasts were off by only about 11% on average, and following its advice earned ₹101 more per quintal than always selling at the main mandi. Every recommendation also shows its risk.",
	},
	{
		q: "Do I need the sensor to use TrackLeaf?",
		a: "No. Price forecasts and selling advice work without it. The sensor adds shelf-life estimates from your actual storage conditions; without it, TrackLeaf uses local weather data instead.",
	},
	{
		q: "Does it need internet at the storage site?",
		a: "No. The sensor works without internet and has its own small screen showing readings and today's advice.",
	},
	{
		q: "Which languages are supported?",
		a: "English, Hindi, Kannada, Telugu, Tamil and Marathi, for every label, sentence and warning.",
	},
	{
		q: "What happens to my data?",
		a: "Your location is rounded to about 1 km, used only to find your district and kept on your phone. Sensor readings are stored locally on your premises.",
	},
];

function Logo() {
	return (
		<>
			<span className="lp-logo-mark" aria-hidden="true">
				🌿
			</span>
			TrackLeaf
		</>
	);
}

export default function Landing() {
	return (
		<div className="lp">
			{/* ---------- Nav ---------- */}
			<header className="lp-nav">
				<div className="lp-wrap lp-nav-inner">
					<a href="#top" className="lp-logo">
						<Logo />
					</a>
					<nav className="lp-links" aria-label="Main">
						<a href="#features">Product</a>
						<a href="#how">How it works</a>
						<a href="#solutions">Solutions</a>
						<a href="#testimonials">Customers</a>
						<a href="#faq">FAQ</a>
					</nav>
					<Link href="/demo" className="lp-btn lp-btn-sm">
						Request a demo
					</Link>
				</div>
			</header>

			<main id="top">
				{/* ---------- Hero ---------- */}
				<section className="lp-hero lp-hero-photo">
					<Image
						src="/images/hero-harvest.jpg"
						alt="Farmers carrying freshly harvested cauliflower out of the field"
						fill
						priority
						sizes="100vw"
						className="lp-hero-bg"
					/>
					<div className="lp-hero-overlay" aria-hidden="true" />
					<div className="lp-wrap lp-hero-grid">
						<div>
							<p className="lp-badge">
								<span className="lp-badge-dot" aria-hidden="true" />
								AI market intelligence for Indian agriculture
							</p>
							<h1 className="lp-h1">
								Know <em>when</em> and <em>where</em> to sell your harvest.
							</h1>
							<p className="lp-lede">
								Mandi prices can swing 30% in a week. TrackLeaf forecasts prices across
								hundreds of mandis, weighs transport and spoilage, and tells you in your
								own language whether to sell today, hold, or move to a better market.
							</p>
							<div className="lp-cta-row">
								<Link href="/demo" className="lp-btn lp-btn-lg">
									Request a demo →
								</Link>
							</div>
							<ul className="lp-hero-ticks">
								<li>5 crops</li>
								<li>4 states</li>
								<li>6 languages</li>
								<li>Works without internet</li>
							</ul>
						</div>

						{/* Mock of the real advice card */}
						<div className="lp-hero-visual">
							<div className="lp-phone" aria-label="Example of TrackLeaf advice">
								<div className="lp-phone-bar">
									<span>Kolar · Tomato · 10 q</span>
									<span>1 Oct 2024</span>
								</div>
								<div className="lp-advice">
									<p className="lp-advice-tag">✅ Recommendation</p>
									<p className="lp-advice-title">
										Sell today at <strong>Chickkaballapura</strong>
									</p>
									<p className="lp-advice-money">≈ ₹28,134</p>
									<p className="lp-advice-sub">for your 10 quintals</p>
								</div>
								<p className="lp-note lp-note-warn">
									📞 This mandi usually quotes higher than Kolar. Phone a trader to
									confirm before you travel.
								</p>
								<p className="lp-note">
									Risk: ~3 in 10 chance prices rise to ₹3,775 (you&apos;d miss ≈
									₹5,650).
								</p>
								<p className="lp-note">
									🧺 Harvested 5 days ago. Tomato keeps ~10 days, so holding 7 more
									days is not advised.
								</p>
							</div>
							<div className="lp-float lp-float-a" aria-hidden="true">
								<span>🌡️</span>
								<div>
									<b>Storage OK</b>
									<small>Safe to hold 4 more days</small>
								</div>
							</div>
							<div className="lp-float lp-float-b" aria-hidden="true">
								<span>🗣️</span>
								<div>
									<b>ಕನ್ನಡ · हिन्दी · मराठी</b>
									<small>+3 more languages</small>
								</div>
							</div>
						</div>
					</div>
				</section>

				{/* ---------- Trust strip ---------- */}
				<section className="lp-trust" aria-label="Data sources">
					<div className="lp-wrap">
						<p>Built on trusted public agricultural and weather data</p>
						<ul>
							{PARTNERS.map((p) => (
								<li key={p}>{p}</li>
							))}
						</ul>
					</div>
				</section>

				{/* ---------- Stats ---------- */}
				<section className="lp-section lp-section-tight">
					<div className="lp-wrap">
						<div className="lp-statband">
							{STATS.map((s) => (
								<div key={s.label} className="lp-stat">
									<p className="lp-stat-value">{s.value}</p>
									<p className="lp-stat-label">{s.label}</p>
								</div>
							))}
						</div>
					</div>
				</section>

				{/* ---------- Problem ---------- */}
				<section className="lp-section">
					<div className="lp-wrap lp-split">
						<div>
							<p className="lp-eyebrow">The problem</p>
							<h2 className="lp-h2">Farmers sell blind. Good harvests still lose money.</h2>
						</div>
						<div className="lp-prose">
							<p>
								A farmer with 10 quintals of tomato has a few days to decide: sell at the
								nearest mandi today, wait for a better price, or travel to another market.
								Today that call is made on word of mouth, with no view of where prices are
								heading or how long the crop will keep.
							</p>
							<p>
								Existing tools show yesterday&apos;s prices or the weather in isolation.
								TrackLeaf joins price forecasts, mandi comparison, logistics and real
								storage conditions into <strong>one decision</strong>.
							</p>
						</div>
					</div>
				</section>

				{/* ---------- Features ---------- */}
				<section id="features" className="lp-section lp-tint">
					<div className="lp-wrap">
						<div className="lp-head-center">
							<p className="lp-eyebrow">Product</p>
							<h2 className="lp-h2">Everything behind a good selling decision.</h2>
							<p className="lp-lede">
								Market forecasts, mandi comparison and storage monitoring in one place.
							</p>
						</div>
						<div className="lp-cards">
							{FEATURES.map((f) => (
								<article key={f.title} className="lp-card lp-card-photo">
									<div className={`lp-card-img ${f.fit === "contain" ? "lp-card-img-art" : ""}`}>
										<Image
											src={f.image}
											alt={f.alt}
											fill
											sizes="(max-width: 640px) 100vw, (max-width: 960px) 50vw, 33vw"
											style={{ objectFit: f.fit, objectPosition: f.focus }}
										/>
									</div>
									<span className="lp-card-icon lp-solution-icon" aria-hidden="true">
										{f.icon}
									</span>
									<h3>{f.title}</h3>
									<p>{f.body}</p>
								</article>
							))}
						</div>
					</div>
				</section>

				{/* ---------- How it works ---------- */}
				<section id="how" className="lp-section">
					<div className="lp-wrap">
						<div className="lp-head-center">
							<p className="lp-eyebrow">How it works</p>
							<h2 className="lp-h2">Three taps to a decision.</h2>
						</div>
						<ol className="lp-steps">
							<li>
								<span className="lp-step-n">1</span>
								<h3>Tell us what you have</h3>
								<p>
									Your district is found from the phone&apos;s location (or pick it).
									Choose crop, harvest date and quantity.
								</p>
							</li>
							<li>
								<span className="lp-step-n">2</span>
								<h3>We run the numbers</h3>
								<p>
									Price forecasts for every mandi nearby, adjusted for unreliable quotes
									and for spoilage while you wait, plus shelf life from your sensor.
								</p>
							</li>
							<li>
								<span className="lp-step-n">3</span>
								<h3>You get one clear answer</h3>
								<p>
									Sell now, hold, or move, with expected rupees for your quantity, the risk
									of being wrong, and the reason in plain words.
								</p>
							</li>
						</ol>
					</div>
				</section>

				{/* ---------- Solutions ---------- */}
				<section id="solutions" className="lp-section lp-tint">
					<div className="lp-wrap">
						<div className="lp-head-center">
							<p className="lp-eyebrow">Solutions</p>
							<h2 className="lp-h2">Built for everyone between the field and the mandi.</h2>
						</div>
						<div className="lp-solutions">
							{SOLUTIONS.map((s) => (
								<article key={s.id} id={s.id} className="lp-solution">
									<div className="lp-solution-img">
										<Image
											src={s.image}
											alt={s.alt}
											fill
											sizes="(max-width: 640px) 100vw, (max-width: 1080px) 50vw, 25vw"
											style={{ objectPosition: s.focus }}
										/>
									</div>
									<span className="lp-card-icon lp-solution-icon" aria-hidden="true">
										{s.icon}
									</span>
									<h3>{s.title}</h3>
									<p>{s.body}</p>
									<ul className="lp-checks lp-checks-sm">
										{s.points.map((pt) => (
											<li key={pt}>{pt}</li>
										))}
									</ul>
								</article>
							))}
						</div>
					</div>
				</section>

				{/* ---------- Storage gallery ---------- */}
				<section id="storage" className="lp-section">
					<div className="lp-wrap">
						<div className="lp-head-center">
							<p className="lp-eyebrow">Storage monitoring</p>
							<h2 className="lp-h2">From cold rooms to godowns, know how long every crate will last.</h2>
							<p className="lp-lede">
								Place a TrackLeaf sensor with your stock. It watches temperature, humidity and
								ripening around the clock and tells you when to sell before quality drops.
							</p>
						</div>
						<div className="lp-gallery">
							<figure className="lp-shot lp-shot-main">
								<Image
									src="/images/storage-watermelon.jpg"
									alt="Crates of watermelon in a cold storage room"
									fill
									sizes="(max-width: 960px) 100vw, 60vw"
								/>
								<figcaption>
									<b>Cold storage</b>
									<span>Track conditions across every aisle</span>
								</figcaption>
							</figure>
							<figure className="lp-shot">
								<Image
									src="/images/storage-banana.jpg"
									alt="Crates of bananas in a ripening room with cooling units"
									fill
									sizes="(max-width: 960px) 100vw, 40vw"
								/>
								<figcaption>
									<b>Ripening rooms</b>
									<span>Catch ripening early</span>
								</figcaption>
							</figure>
							<figure className="lp-shot">
								<Image
									src="/images/storage-fruit-crates.jpg"
									alt="Stacked wooden crates of fruit in a storage room"
									fill
									sizes="(max-width: 960px) 100vw, 40vw"
								/>
								<figcaption>
									<b>Warehouses</b>
									<span>Plan when to release stock</span>
								</figcaption>
							</figure>
						</div>
					</div>
				</section>

				{/* ---------- Testimonials ---------- */}
				<section id="testimonials" className="lp-section">
					<div className="lp-wrap">
						<div className="lp-head-center">
							<p className="lp-eyebrow">Customers</p>
							<h2 className="lp-h2">What growers and partners say.</h2>
						</div>
						<div className="lp-quotes">
							{TESTIMONIALS.map((t) => (
								<figure key={t.name} className="lp-quote">
									<div className="lp-stars" aria-hidden="true">
										★★★★★
									</div>
									<blockquote>“{t.quote}”</blockquote>
									<figcaption>
										<span className="lp-avatar" aria-hidden="true">
											{t.initials}
										</span>
										<span>
											<b>{t.name}</b>
											<small>{t.place}</small>
										</span>
									</figcaption>
								</figure>
							))}
						</div>
					</div>
				</section>

				{/* ---------- FAQ ---------- */}
				<section id="faq" className="lp-section lp-tint">
					<div className="lp-wrap lp-faq-grid">
						<div>
							<p className="lp-eyebrow">FAQ</p>
							<h2 className="lp-h2">Questions, answered.</h2>
							<p className="lp-lede">
								Can&apos;t find what you&apos;re looking for?{" "}
								<Link href="/demo" className="lp-inline-link">
									Get in touch
								</Link>
								.
							</p>
						</div>
						<div className="lp-faq">
							{FAQS.map((f) => (
								<details key={f.q}>
									<summary>{f.q}</summary>
									<p>{f.a}</p>
								</details>
							))}
						</div>
					</div>
				</section>

				{/* ---------- Final CTA ---------- */}
				<section className="lp-section lp-section-tight">
					<div className="lp-wrap">
						<div className="lp-cta-card">
							<div>
								<h2 className="lp-h2">Your next harvest deserves a better price.</h2>
								<p>
									See TrackLeaf on your crops and mandis. Tell us a little about you and
									we&apos;ll set up a walkthrough.
								</p>
							</div>
							<Link href="/demo" className="lp-btn lp-btn-light lp-btn-lg">
								Request a demo →
							</Link>
						</div>
					</div>
				</section>
			</main>

			{/* ---------- Footer ---------- */}
			<footer className="lp-footer">
				<div className="lp-wrap">
					<div className="lp-footer-cols">
						<div className="lp-footer-brand">
							<p className="lp-logo">
								<Logo />
							</p>
							<p className="lp-footer-tag">
								Predictive, data-driven selling decisions for Indian agriculture.
							</p>
						</div>
						<div>
							<h4>Product</h4>
							<a href="#features">Features</a>
							<a href="#how">How it works</a>
							<a href="#faq">FAQ</a>
						</div>
						<div>
							<h4>Solutions</h4>
							<a href="#farmers">Farmers</a>
							<a href="#fpos">FPOs</a>
							<a href="#traders">Traders</a>
							<a href="#warehouses">Warehouses</a>
						</div>
						<div>
							<h4>Company</h4>
							<Link href="/demo">Contact us</Link>
							<Link href="/demo">Request a demo</Link>
						</div>
					</div>
					<div className="lp-footer-bottom">
						<p>© 2026 TrackLeaf. Made in India.</p>
					</div>
				</div>
			</footer>
		</div>
	);
}
