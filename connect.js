// ===== BACKEND CONNECTION: paste just above </script> in your page =====
const BACKEND_URL = ""; // e.g. "https://your-name.ngrok-free.dev" (no / at the end)
const NGROK = { "ngrok-skip-browser-warning": "true" };
const EXTRA = {
  en: { consent: "I agree to save my name, mobile number and village",
        need: "Enter your village and tick the consent box.",
        fail: "Could not reach the server. Please try again." },
  te: { consent: "నా పేరు, మొబైల్ నంబర్, గ్రామం సేవ్ చేయడానికి అంగీకరిస్తున్నాను",
        need: "మీ గ్రామం పేరు ఇచ్చి, అంగీకార పెట్టెను టిక్ చేయండి.",
        fail: "సర్వర్‌ను చేరలేకపోయాం. మళ్లీ ప్రయత్నించండి." }
};

// Consent checkbox
const consentLabel = document.createElement("label");
consentLabel.innerHTML = '<input id="consent" type="checkbox"> <span></span>';
$("login").before(consentLabel);
const showConsent = () => consentLabel.querySelector("span").textContent = EXTRA[lang].consent;
showConsent();
$("lang").addEventListener("click", showConsent);

// Daily messages need the Apps Script address, so hide them without it
if (!SCRIPT_URL) {
  $("wantDaily").checked = $("wantDaily").defaultChecked = false;
  $("wantDaily").parentElement.style.display = "none";
  $("dailySms").style.display = "none";
  subscribe = async () => {};
}

// Save new members in the database first, then let the page log them in
let savedInDb = false, sending = false;
document.addEventListener("submit", async event => {
  if (event.target.id !== "auth" || event.submitter?.value !== "register") return;
  if (!BACKEND_URL || savedInDb) return;
  const name = $("name").value.trim(), mobile = $("mobile").value.trim();
  const village = $("village").value.trim();
  // The page's own code shows these messages
  if (!/^[0-9]{10}$/.test(mobile) || !name || load("farmMembers", {})[mobile]) return;

  event.preventDefault();
  event.stopPropagation();
  if (!village || !$("consent").checked) { $("authMsg").textContent = EXTRA[lang].need; return; }
  if (sending) return;
  sending = true;
  try {
    const reply = await fetch(BACKEND_URL + "/register", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...NGROK },
      body: JSON.stringify({ name, village, mobile, consent: true })
    });
    // 409 means this farmer is already in the database
    if (!reply.ok && reply.status !== 409) throw new Error(reply.status);
    savedInDb = true;
    $("auth").requestSubmit($("register"));
    savedInDb = false;
  } catch (error) {
    $("authMsg").textContent = EXTRA[lang].fail;
  }
  sending = false;
}, true);

// Save tomorrow's forecast and alerts when a member searches
function saveForecast() {
  const city = $("place").value.trim();
  if (!BACKEND_URL || !member || !city) return;
  fetch(BACKEND_URL + "/weather?city=" + encodeURIComponent(city), { headers: NGROK })
    .catch(error => console.log("Forecast not saved:", error));
}
$("form").addEventListener("submit", saveForecast);
saveForecast();
