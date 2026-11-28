import Link from "next/link";
import DemoForm from "./DemoForm";
import "../landing.css";

export const metadata = {
	title: "Request a demo · TrackLeaf",
	description:
		"Tell us about your farm, FPO or business and we'll show you TrackLeaf on your crops and mandis.",
};

export default function DemoPage() {
	return (
		<div className="lp">
			<header className="lp-nav">
				<div className="lp-wrap lp-nav-inner">
					<Link href="/" className="lp-logo">
						<span className="lp-logo-mark" aria-hidden="true">
							🌿
						</span>
						TrackLeaf
					</Link>
					<Link href="/" className="lp-back">
						← Back to home
					</Link>
				</div>
			</header>

			<main className="lp-section lp-demo">
				<div className="lp-wrap lp-demo-grid">
					<div>
						<p className="lp-eyebrow">Request a demo</p>
						<h1 className="lp-h2">See TrackLeaf on your crops and mandis.</h1>
						<p className="lp-lede">
							Tell us a little about you. We&apos;ll get in touch to set up a
							walkthrough of price forecasts, sell-or-hold advice and on-site shelf-life
							monitoring for your district.
						</p>
						<ul className="lp-checks">
							<li>
								<b>Live forecasts</b> for your crop and nearby mandis
							</li>
							<li>
								<b>Sell, hold or move</b> advice with its risk shown upfront
							</li>
							<li>
								<b>Storage sensor</b> that tells you how long your crop will keep
							</li>
							<li>
								<b>Your language:</b> English, हिन्दी, ಕನ್ನಡ, తెలుగు, தமிழ், मराठी
							</li>
						</ul>
					</div>
					<DemoForm />
				</div>
			</main>

			<footer className="lp-footer lp-footer-slim">
				<div className="lp-wrap lp-footer-bottom">
					<p>© 2026 TrackLeaf. Made in India.</p>
				</div>
			</footer>
		</div>
	);
}
