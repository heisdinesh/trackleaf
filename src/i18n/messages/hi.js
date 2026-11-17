const hi = {
	"lang.label": "भाषा",
	"dev.label": "डेव मोड",
	"dev.onTitle": "पूरी जानकारी दिखाई जा रही है",
	"dev.offTitle": "सरल दृश्य दिखाया जा रहा है",
	"page.title": "अपनी फसल कब बेचें, यह तय करें",
	"page.lede":
		"अगले 7 और 30 दिनों के मंडी भाव का अनुमान, सीधी सलाह में: रुकें, अभी बेचें, या पास की मंडी में बेचें।",
	"footer.copyright": "© 2026 TrackLeaf · भाव: Agmarknet (data.gov.in)",
	"footer.tagline": "उगाने वालों के लिए बनाया गया",

	"form.aria": "फसल और मंडी",
	"form.crop": "फसल",
	"form.cropPlaceholder": "फसल चुनें",
	"form.mandi": "मंडी",
	"form.mandiLoading": "मंडियाँ लोड हो रही हैं…",
	"form.mandiNeedsCrop": "पहले फसल चुनें",
	"form.date": "बेचने की तारीख",
	"form.dateHint":
		"भाव का डेटा {start} – {end} तक है। पुरानी तारीख चुनकर देखें कि सलाह सही होती या नहीं।",
	"form.qty": "मात्रा (क्विंटल)",
	"form.submit": "बेचने की सलाह पाएँ",
	"form.submitting": "अनुमान लगाया जा रहा है…",

	"error.noMandis": "{crop} के लिए कोई मंडी उपलब्ध नहीं",
	"error.network":
		"अनुमान सेवा से संपर्क नहीं हो पा रहा। क्या यह पोर्ट 8010 पर चल रही है?",
	"error.generic": "कुछ गड़बड़ हो गई",

	"crop.tomato": "टमाटर",
	"crop.onion": "प्याज़",
	"crop.potato": "आलू",
	"crop.banana": "केला",
	"crop.mango": "आम",

	"action.HOLD": "7 दिन रुकें",
	"action.SELL_NOW": "अभी बेचें",
	"action.SELL_NEARBY": "पास की मंडी में बेचें",

	"unit.perQ": "{value}/क्विं.",

	"simple.aria": "सलाह",
	"simple.loadingTitle": "आपकी सलाह तैयार हो रही है…",
	"simple.loadingText": "आज के भाव और पिछली सलाह कैसी रही, यह देखा जा रहा है।",
	"simple.headline.SELL_NOW": "आज बेचें",
	"simple.headline.HOLD": "7 दिन रुकें, फिर बेचें",
	"simple.headline.SELL_NEARBY": "पास की मंडी में बेचें",
	"simple.confidence.low": "ज़्यादा पक्का नहीं",
	"simple.confidence.medium": "काफ़ी हद तक पक्का",
	"simple.confidence.high": "पूरा भरोसा",
	"simple.hold.reason":
		"{crop} का भाव बढ़ सकता है। खराबी के बाद भी, रुकने से आज बेचने की तुलना में लगभग {gain} ज़्यादा मिल सकते हैं।",
	"simple.hold.caution": "भाव गिर भी सकते हैं। यह अनुमान है, वादा नहीं।",
	"simple.nearby.reason":
		"{nearby} मंडी में आज भाव {price} था। ढुलाई के बाद आपको {market} से लगभग {gain} ज़्यादा मिल सकते हैं।",
	"simple.nearby.caution":
		"{nearby} में अक्सर भाव ऊँचा बताया जाता है। माल ले जाने से पहले वहाँ के व्यापारी को फ़ोन करके भाव पक्का करें।",
	"simple.sellNow.reason":
		"रुकना फ़ायदेमंद नहीं: खराबी के बाद 7 दिन में आपकी फसल की कीमत आज के {price} प्रति क्विंटल से कम होने की संभावना है।",
	"simple.expect": "आपको लगभग मिल सकते हैं",
	"simple.forQty": "आपके {qty} क्विंटल के लिए",
	"simple.priceToday": "आज का भाव",
	"simple.perQuintalAt": "प्रति क्विंटल, {market} में",
	"simple.next7": "अगले 7 दिन",
	"simple.likelyRange": "संभावित {lo} – {hi} प्रति क्विंटल",
	"simple.trend.unsure": "🤷 कहना मुश्किल",
	"simple.trend.up": "📈 बढ़ने की संभावना",
	"simple.trend.down": "📉 घटने की संभावना",
	"simple.outcome.right":
		"👍 पीछे देखें तो यही सबसे अच्छा फ़ैसला था। (एक हफ़्ते बाद {market} में भाव: {price})",
	"simple.outcome.wrong":
		"👎 पीछे देखें तो यह सबसे अच्छा फ़ैसला नहीं था। कुल मिलाकर लगभग {total} का नुकसान हुआ।",
	"simple.aiSource": "यह सलाह AI (Gemini) ने अनुमान के डेटा से लिखी है।",

	"advice.priceToday": "आज का भाव",
	"advice.perQuintal": "प्रति क्विंटल",
	"advice.expected7": "7 दिन में अनुमान",
	"advice.likely": "संभावित {lo}–{hi}",
	"advice.holdWorth": "रुकने पर कीमत",
	"advice.afterSpoilage": "{pct}% खराबी के बाद",
	"advice.whatHappened": "असल में क्या हुआ:",
	"advice.actualPrice": "{date} को भाव {price} था।",
	"advice.wasBest": "यह सलाह सबसे अच्छा फ़ैसला थी।",
	"advice.wasWrong":
		"पीछे देखें तो सबसे अच्छा फ़ैसला: {action}। इस सलाह से लगभग {perQ} का नुकसान हुआ ({qty} क्विं. पर {total})।",
	"ai.loading": "Gemini सलाह: लोड हो रही है…",
	"ai.unavailable": "Gemini सलाह उपलब्ध नहीं: {error}",
	"ai.says": "Gemini की सलाह: {action}",
	"ai.agrees": "नियम से सहमत",
	"ai.disagrees": "नियम से असहमत",
	"ai.confidence": "भरोसा: {level}",

	"result.forecastAria": "भाव का अनुमान",
	"result.priceAt": "{market} में {crop} का भाव",
	"result.priceSub": "मॉडल थोक भाव, ₹ प्रति क्विंटल",
	"result.nearbyAria": "पास की मंडियाँ",
	"result.nearbyTitle": "आज पास की मंडियाँ",
	"result.nearbySub": "{market} वाला ही ज़िला",
	"result.trustAria": "पिछला रिकॉर्ड",
	"result.trustTitle": "क्या इस अनुमान पर भरोसा करें?",
	"result.trustSub": "ऐसे डेटा पर दो सरल नियमों से तुलना, जो मॉडल ने कभी नहीं देखा",

	"table.horizon": "अवधि",
	"table.days": "{n} दिन",
	"table.ourForecast": "हमारा अनुमान",
	"table.ourModel": "हमारा मॉडल",
	"table.naive": "कल = आज",
	"table.lastYear": "पिछले साल यही हफ़्ता",
	"table.actual": "असल",
	"table.notKnown": "अभी पता नहीं",
	"table.verdict": "नतीजा",
	"table.nForecasts": "{n} अनुमान",

	"nearby.none": "इस तारीख को {market} के ज़िले की किसी और मंडी ने भाव नहीं बताया।",
	"nearby.mandi": "मंडी",
	"nearby.reported": "आज बताया गया भाव",
	"nearby.usualGap": "{market} से सामान्य अंतर",
	"nearby.realistic": "आपके लिए वास्तविक",
	"nearby.net": "ढुलाई के बाद शुद्ध",
	"nearby.note":
		"छोटी मंडियाँ अलग ग्रेड या कम आवक के कारण अक्सर रोज़ ऊँचा भाव बताती हैं। आज के अंतर में से सिर्फ़ सामान्य अंतर से ऊपर वाला हिस्सा गिना जाता है, और कभी भी मंडी के बताए भाव से ज़्यादा नहीं। ढुलाई {cost} मानी गई है।",

	"chart.legendObserved": "बेचने की तारीख तक भाव",
	"chart.legendForecast": "अनुमान · छायांकित = संभावित दायरा (p10–p90)",
	"chart.legendActual": "असल में क्या हुआ",
	"chart.aria": "{date} तक मॉडल भाव का इतिहास और अनुमान",
	"chart.sellingDate": "बेचने की तारीख",
	"chart.pointLabel": "{h} दिन: {price}",
	"chart.actualPrice": "असल भाव",
	"chart.modalPrice": "मॉडल भाव",
	"chart.forecastTip": "{h} दिन का अनुमान ({lo}–{hi})",
	"chart.noPrice": "इस दिन कोई भाव नहीं आया",
	"chart.showTable": "तालिका के रूप में देखें",
	"chart.date": "तारीख",
	"chart.modalPriceCol": "मॉडल भाव",
	"chart.type": "प्रकार",
	"chart.typeActual": "असल (बेचने की तारीख के बाद)",
	"chart.typeObserved": "दर्ज",
	"chart.typeForecast": "{h} दिन का अनुमान",

	"track.loading":
		"{market} के पिछले अनुमानों की जाँच हो रही है… (पहली बार ~20 सेकंड लग सकते हैं)",
	"track.notEnough": "पर्याप्त डेटा नहीं",
	"track.beatsBoth": "✓ दोनों से बेहतर",
	"track.losesNaive": "! कल = आज से पीछे",
	"track.losesLastYear": "! पिछले साल के इसी हफ़्ते से पीछे",
	"track.losesBoth": "✕ दोनों से पीछे",
	"track.intro":
		"सबसे हाल के महीनों पर अलग रखा गया टेस्ट ({period})। त्रुटि WAPE है: असल भाव के हिस्से के रूप में औसत चूक। कम बेहतर है।",
	"track.pastHeading": "पहले सलाह कैसी रही",
	"track.fact.whole":
		"{days} कारोबारी दिनों में सलाह {pct} बार सबसे अच्छा फ़ैसला रही और पूरी जानकारी वाले फ़ैसले की तुलना में औसतन {loss} का नुकसान हुआ (हमेशा यहीं बेचने पर: {sellLoss})।",
	"track.fact.forecast":
		"सिर्फ़ अनुमान (रुकें या अभी बेचें) {pct} बार सही रहा और औसतन {loss} का नुकसान हुआ, जबकि कभी न रुकने पर {neverLoss}।",
	"track.fact.spikes":
		"तेज़ उछाल (एक हफ़्ते में >30%): इनमें से {count} में मॉडल 30% से कम दिनों पर रुकें-या-बेचें सही बता पाया, यानी तेज़ी से ठीक पहले यह अक्सर “बेचें” कहता है।",
	"track.fact.spikeCount": "{total} में से {missed}",
	"track.fact.worst":
		"सबसे खराब फ़ैसला: {date}, जिससे सबसे अच्छे फ़ैसले की तुलना में {loss} का नुकसान हुआ।",
	"track.allSpikes": "सभी {n} भाव उछाल",
	"track.window": "अवधि",
	"track.move": "बदलाव",
	"track.adviceBest": "सलाह सबसे अच्छी",
	"track.avgLoss": "औसत नुकसान",
	"track.worst": "सबसे खराब",
	"track.upTo": "{arrow} {pct}% तक",
};

export default hi;
