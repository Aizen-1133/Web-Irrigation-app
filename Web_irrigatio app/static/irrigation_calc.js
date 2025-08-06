// irrigation_calc.js
function calculateWaterRequirement(landArea, unit, idealMoisture, currentMoisture, rootDepth, irrigationEfficiency) {
  // Convert land area to square meters if needed
  let areaSqm = landArea;
  if (unit === "acres") {
    areaSqm = landArea * 4046.86; // 1 acre = 4046.86 sqm
  }

  // Calculate moisture deficit
  let moistureDeficit = idealMoisture - currentMoisture;
  if (moistureDeficit < 0) moistureDeficit = 0;

  // Calculate water needed in liters
  // Water needed = moisture deficit (mm) * area (sqm) * rootDepth (m) / irrigation efficiency
  // rootDepth converted from mm to meters by dividing by 1000
  let waterNeeded = moistureDeficit * areaSqm * (rootDepth / 1000) / irrigationEfficiency;

  // Round result to two decimals
  return Math.round(waterNeeded * 100) / 100;
}
