// Source of truth for message keys. Other languages fall back to these strings for any missing key.
// `{name}` placeholders are filled by t(key, { name }).
const en = {
	// Header / controls
	"lang.label": "Language",
	"dev.label": "Dev mode",
	"dev.onTitle": "Showing full details",
	"dev.offTitle": "Showing simple view",
	"page.title": "Plan When to Sell Your Harvest",
	"page.lede":
		"Mandi price forecast for the next 7 and 30 days, turned into plain advice: hold, sell now, or sell at a nearby mandi.",
	"footer.copyright": "© 2026 TrackLeaf · Prices: Agmarknet via data.gov.in",
	"footer.tagline": "Made for the people who grow",

	// Form
	"form.aria": "Crop and mandi",
	"form.crop": "Crop",
	"form.cropPlaceholder": "Choose a crop",
	"form.mandi": "Mandi",
	"form.mandiLoading": "Loading mandis…",
	"form.mandiNeedsCrop": "Choose a crop first",
	"form.date": "Selling date",
	"form.dateHint":
		"Price data runs {start} – {end}. Pick a past date to see whether the advice would have been right.",
	"form.qty": "Quantity (quintals)",
	"form.submit": "Get selling advice",
	"form.submitting": "Forecasting…",

	// Errors
	"error.noMandis": "No modelled mandis for {crop}",
	"error.network":
		"Can't reach the forecast service. Is it running on port 8010?",
	"error.generic": "Something went wrong",

	// Crops (values from /meta)
	"crop.tomato": "Tomato",
	"crop.onion": "Onion",
	"crop.potato": "Potato",
	"crop.banana": "Banana",
	"crop.mango": "Mango",

	// Actions
	"action.HOLD": "Hold for 7 days",
	"action.SELL_NOW": "Sell now",
	"action.SELL_NEARBY": "Sell at a nearby mandi",

	// Units
	"unit.perQ": "{value}/q",

	// Simple (farmer) view
	"simple.aria": "Advice",
	"simple.loadingTitle": "Preparing your advice…",
	"simple.loadingText":
		"Looking at today's prices and how past advice turned out.",
	"simple.headline.SELL_NOW": "Sell today",
	"simple.headline.HOLD": "Wait 7 days, then sell",
	"simple.headline.SELL_NEARBY": "Sell at a nearby mandi",
	"simple.confidence.low": "Not very sure",
	"simple.confidence.medium": "Fairly sure",
	"simple.confidence.high": "Quite sure",
	"simple.hold.reason":
		"{crop} price may go up. Even after spoilage, waiting could give you about {gain} more than selling today.",
	"simple.hold.caution":
		"Prices can also fall. This is a forecast, not a promise.",
	"simple.nearby.reason":
		"{nearby} mandi quoted {price} today. After transport you may get about {gain} more than at {market}.",
	"simple.nearby.caution":
		"{nearby} often quotes high. Phone a trader there to confirm the rate before you transport.",
	"simple.sellNow.reason":
		"Waiting is not worth it: after spoilage, your crop would likely be worth less in 7 days than today's {price} per quintal.",
	"simple.expect": "You can expect roughly",
	"simple.forQty": "for your {qty} quintals",
	"simple.priceToday": "Price today",
	"simple.perQuintalAt": "per quintal at {market}",
	"simple.next7": "Next 7 days",
	"simple.likelyRange": "likely {lo} – {hi} per quintal",
	"simple.trend.unsure": "🤷 Hard to say",
	"simple.trend.up": "📈 Likely up",
	"simple.trend.down": "📉 Likely down",
	"simple.outcome.right":
		"👍 Looking back, this was the best choice. (Price at {market} a week later: {price})",
	"simple.outcome.wrong":
		"👎 Looking back, this was not the best choice. It cost about {total} in total.",
	"simple.aiSource": "Advice written by AI (Gemini) from the forecast data.",

	// Advice card (dev mode)
	"advice.priceToday": "Price today",
	"advice.perQuintal": "per quintal",
	"advice.expected7": "Expected in 7 days",
	"advice.likely": "likely {lo}–{hi}",
	"advice.holdWorth": "Worth if you hold",
	"advice.afterSpoilage": "after {pct}% spoilage",
	"advice.whatHappened": "What actually happened:",
	"advice.actualPrice": "the price on {date} was {price}.",
	"advice.wasBest": "This advice was the best choice.",
	"advice.wasWrong":
		"Best choice in hindsight: {action}. Following this advice cost about {perQ} ({total} for {qty} q).",
	"ai.loading": "Gemini advice: loading…",
	"ai.unavailable": "Gemini advice unavailable: {error}",
	"ai.says": "Gemini says: {action}",
	"ai.agrees": "agrees with the rule",
	"ai.disagrees": "disagrees with the rule",
	"ai.confidence": "confidence {level}",

	// Result sections (dev mode)
	"result.forecastAria": "Price forecast",
	"result.priceAt": "{crop} price at {market}",
	"result.priceSub": "Modal wholesale price, ₹ per quintal",
	"result.nearbyAria": "Nearby mandis",
	"result.nearbyTitle": "Nearby mandis today",
	"result.nearbySub": "Same district as {market}",
	"result.trustAria": "Track record",
	"result.trustTitle": "Can you trust this forecast?",
	"result.trustSub":
		"Compared with two simple rules on data the model never saw",

	// Tables
	"table.horizon": "Horizon",
	"table.days": "{n} days",
	"table.ourForecast": "Our forecast",
	"table.ourModel": "Our model",
	"table.naive": "Tomorrow = today",
	"table.lastYear": "Same week last year",
	"table.actual": "Actual",
	"table.notKnown": "not known yet",
	"table.verdict": "Verdict",
	"table.nForecasts": "{n} forecasts",

	// Nearby mandis
	"nearby.none":
		"No other mandi in {market}'s district reported a price on this date.",
	"nearby.mandi": "Mandi",
	"nearby.reported": "Reported today",
	"nearby.usualGap": "Usual gap vs {market}",
	"nearby.realistic": "Realistic for you",
	"nearby.net": "Net after transport",
	"nearby.note":
		"Small mandis often report higher prices every day because of different grades or thin volumes. Only the part of today's gap above the usual gap is counted, and never more than the mandi actually quoted. Transport is assumed at {cost}.",

	// Price chart
	"chart.legendObserved": "Price up to selling date",
	"chart.legendForecast": "Forecast · shaded = likely range (p10–p90)",
	"chart.legendActual": "What actually happened",
	"chart.aria": "Modal price history up to {date} with forecasts",
	"chart.sellingDate": "Selling date",
	"chart.pointLabel": "{h}d: {price}",
	"chart.actualPrice": "actual price",
	"chart.modalPrice": "modal price",
	"chart.forecastTip": "{h}-day forecast ({lo}–{hi})",
	"chart.noPrice": "No price reported this day",
	"chart.showTable": "Show as table",
	"chart.date": "Date",
	"chart.modalPriceCol": "Modal price",
	"chart.type": "Type",
	"chart.typeActual": "Actual (after selling date)",
	"chart.typeObserved": "Observed",
	"chart.typeForecast": "{h}-day forecast",

	// Track record
	"track.loading":
		"Scoring past forecasts for {market}… (first time can take ~20 s)",
	"track.notEnough": "not enough data",
	"track.beatsBoth": "✓ Beats both",
	"track.losesNaive": "! Loses to tomorrow = today",
	"track.losesLastYear": "! Loses to same week last year",
	"track.losesBoth": "✕ Loses to both",
	"track.intro":
		"Held-out test on the most recent months ({period}). Error is WAPE: average miss as a share of the actual price. Lower is better.",
	"track.pastHeading": "How the advice did in the past",
	"track.fact.whole":
		"Over {days} trading days, the advice was the best choice {pct} of the time and lost {loss} on average vs perfect hindsight (always selling here: {sellLoss}).",
	"track.fact.forecast":
		"The forecast alone (hold vs sell now) was right {pct} of the time and lost {loss} on average, compared with {neverLoss} for simply never holding.",
	"track.fact.spikes":
		"Sharp price rises (>30% in a week): the model called hold-or-sell correctly on fewer than 30% of days in {count} of them, so it tends to say “sell” just before a rally.",
	"track.fact.spikeCount": "{missed} of {total}",
	"track.fact.worst":
		"Worst call: {date}, which cost {loss} compared with the best choice.",
	"track.allSpikes": "All {n} price spikes",
	"track.window": "Window",
	"track.move": "Move",
	"track.adviceBest": "Advice best",
	"track.avgLoss": "Avg loss",
	"track.worst": "Worst",
	"track.upTo": "{arrow} up to {pct}%",
};

export default en;
