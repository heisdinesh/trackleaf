"use client";

import AdvicePage from "@/components/forecast/AdvicePage";

// Same page, but the decision uses the shelf-life model (weather since harvest + storage type).
export default function ShelfLifePage() {
	return <AdvicePage withShelfLife />;
}
