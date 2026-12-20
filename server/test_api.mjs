import assert from "node:assert/strict";

const BASE = process.env.API_URL || "http://localhost:3001";

async function getJson(path) {
  const res = await fetch(`${BASE}${path}`);
  assert.equal(res.status, 200, `Expected 200 for ${path}, got ${res.status}`);
  return res.json();
}

async function run() {
  console.log("Running KSRTC API tests against", BASE);

  const health = await getJson("/api/health");
  assert.equal(health.status, "ok");

  const stats = await getJson("/api/stats");
  assert.ok(stats.total_stations >= 150, `Expected >= 150 stations, got ${stats.total_stations}`);
  assert.ok(stats.total_schedules > 30000, `Expected > 30000 schedules, got ${stats.total_schedules}`);
  console.log(`  [PASS] /api/stats (${stats.total_schedules} schedules, ${stats.active_stations}/${stats.total_stations} stations)`);

  // Alias search: Bangalore -> Dharmasthala
  const search1 = await getJson("/api/search?from=Bangalore&to=Dharmasthala&limit=10");
  assert.ok(search1.total > 0, "Expected results for Bangalore -> Dharmasthala");
  console.log(`  [PASS] /api/search?from=Bangalore&to=Dharmasthala (${search1.total} matches)`);

  // Via + Service + Time Window filter
  const search2 = await getJson("/api/search?via=Hassan&service=Rajahamsa&timeFrom=18:00&timeTo=23:59");
  for (const r of search2.results) {
    assert.equal(r.service_category, "Rajahamsa");
    assert.ok(r.departure_minutes >= 18 * 60 && r.departure_minutes <= 23 * 60 + 59);
  }
  console.log(`  [PASS] /api/search via=Hassan & Rajahamsa evening (${search2.total} matches)`);

  // FTS5 free-text search
  const search3 = await getJson("/api/search?q=Airavat");
  assert.ok(search3.total > 0, "Expected FTS5 matches for Airavat");
  console.log(`  [PASS] /api/search?q=Airavat (${search3.total} matches)`);

  // Autocomplete
  const suggest = await getJson("/api/suggest?field=place&q=shiv");
  assert.ok(
    suggest.suggestions.some((s) => s.value.includes("SHIVAMOGGA")),
    "Expected SHIVAMOGGA in suggest results for 'shiv'"
  );
  console.log(`  [PASS] /api/suggest?field=place&q=shiv -> ${suggest.suggestions[0].label}`);

  // Stations directory
  const stations = await getJson("/api/stations");
  assert.ok(stations.total >= 150);
  console.log(`  [PASS] /api/stations (${stations.total} stations)`);

  console.log("\nAll KSRTC API tests PASSED!");
}

run().catch((err) => {
  console.error("TEST FAILED:", err);
  process.exit(1);
});
