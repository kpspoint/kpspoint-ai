"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";

const PIXEL_ID = "1494610486118073";
const CONSENT_STORAGE_KEY = "kpspoint_meta_pixel_consent";
const LANGUAGE_STORAGE_KEY = "kpspoint_language";

type Consent = "pending" | "granted" | "denied" | "unset";
type Language =
  | "English"
  | "Malayalam"
  | "Tamil"
  | "Hindi"
  | "Arabic"
  | "Urdu"
  | "Kannada"
  | "Telugu";
type PixelArgument = string | number;
type PixelFunction = {
  (...args: PixelArgument[]): void;
  callMethod?: (...args: PixelArgument[]) => void;
  queue?: PixelArgument[][];
  push?: (...args: PixelArgument[]) => void;
  loaded?: boolean;
  version?: string;
};

declare global {
  interface Window {
    fbq?: PixelFunction;
    _fbq?: PixelFunction;
  }
}

const copy: Record<
  Language,
  { message: string; accept: string; reject: string; settings: string }
> = {
  English: {
    message:
      "We use Meta Pixel to measure ad performance. It runs only if you allow it. You can reject and continue using the site.",
    accept: "Allow",
    reject: "Reject",
    settings: "Privacy settings",
  },
  Malayalam: {
    message:
      "പരസ്യങ്ങളുടെ ഫലം അളക്കാൻ Meta Pixel ഉപയോഗിക്കുന്നു. നിങ്ങൾ സമ്മതിച്ചാൽ മാത്രമേ ഇത് പ്രവർത്തിക്കൂ. നിരസിച്ചാലും സൈറ്റ് ഉപയോഗിക്കാം.",
    accept: "അനുവദിക്കുക",
    reject: "നിരസിക്കുക",
    settings: "സ്വകാര്യതാ ക്രമീകരണങ്ങൾ",
  },
  Tamil: {
    message:
      "விளம்பரங்களின் செயல்திறனை அளவிட Meta Pixel பயன்படுத்தப்படுகிறது. நீங்கள் அனுமதித்தால் மட்டுமே இது செயல்படும். நிராகரித்தாலும் தளத்தைப் பயன்படுத்தலாம்.",
    accept: "அனுமதி",
    reject: "நிராகரி",
    settings: "தனியுரிமை அமைப்புகள்",
  },
  Hindi: {
    message:
      "विज्ञापनों का प्रदर्शन मापने के लिए Meta Pixel का उपयोग होता है। यह आपकी अनुमति के बाद ही चलेगा। मना करने पर भी आप साइट का उपयोग कर सकते हैं।",
    accept: "अनुमति दें",
    reject: "अस्वीकार करें",
    settings: "गोपनीयता सेटिंग",
  },
  Arabic: {
    message:
      "نستخدم Meta Pixel لقياس أداء الإعلانات. لن يعمل إلا بعد موافقتك، ويمكنك الرفض ومواصلة استخدام الموقع.",
    accept: "موافقة",
    reject: "رفض",
    settings: "إعدادات الخصوصية",
  },
  Urdu: {
    message:
      "اشتہارات کی کارکردگی ناپنے کے لیے Meta Pixel استعمال ہوتا ہے۔ یہ صرف آپ کی اجازت کے بعد چلے گا۔ انکار کرنے کے باوجود آپ ویب سائٹ استعمال کر سکتے ہیں۔",
    accept: "اجازت دیں",
    reject: "انکار کریں",
    settings: "رازداری کی ترتیبات",
  },
  Kannada: {
    message:
      "ಜಾಹೀರಾತಿನ ಕಾರ್ಯಕ್ಷಮತೆಯನ್ನು ಅಳೆಯಲು Meta Pixel ಬಳಸಲಾಗುತ್ತದೆ. ನೀವು ಅನುಮತಿಸಿದಾಗ ಮಾತ್ರ ಇದು ಕಾರ್ಯನಿರ್ವಹಿಸುತ್ತದೆ. ನಿರಾಕರಿಸಿದರೂ ತಾಣವನ್ನು ಬಳಸಬಹುದು.",
    accept: "ಅನುಮತಿಸಿ",
    reject: "ನಿರಾಕರಿಸಿ",
    settings: "ಗೌಪ್ಯತೆ ಸೆಟ್ಟಿಂಗ್‌ಗಳು",
  },
  Telugu: {
    message:
      "ప్రకటనల పనితీరును కొలవడానికి Meta Pixel ఉపయోగిస్తాము. మీరు అనుమతించినప్పుడే ఇది పనిచేస్తుంది. నిరాకరించినా సైట్‌ను ఉపయోగించవచ్చు.",
    accept: "అనుమతించు",
    reject: "నిరాకరించు",
    settings: "గోప్యతా సెట్టింగ్‌లు",
  },
};

function isLanguage(value: string | null): value is Language {
  return value !== null && Object.prototype.hasOwnProperty.call(copy, value);
}

export default function MetaPixelConsent() {
  const pathname = usePathname();
  const [consent, setConsent] = useState<Consent>("pending");
  const [language, setLanguage] = useState<Language>("English");
  const lastTrackedPath = useRef<string | null>(null);

  useEffect(() => {
    const savedConsent = localStorage.getItem(CONSENT_STORAGE_KEY);
    setConsent(
      savedConsent === "granted" || savedConsent === "denied"
        ? savedConsent
        : "unset",
    );

    const updateLanguage = () => {
      const savedLanguage = localStorage.getItem(LANGUAGE_STORAGE_KEY);
      setLanguage(isLanguage(savedLanguage) ? savedLanguage : "English");
    };

    updateLanguage();
    window.addEventListener("kpspoint-language-change", updateLanguage);
    return () =>
      window.removeEventListener("kpspoint-language-change", updateLanguage);
  }, []);

  useEffect(() => {
    if (consent === "denied") {
      window.fbq?.("consent", "revoke");
      lastTrackedPath.current = null;
      return;
    }

    if (consent !== "granted") return;

    let pixel = window.fbq;
    if (!pixel) {
      const queue: PixelArgument[][] = [];
      pixel = (...args: PixelArgument[]) => {
        if (pixel?.callMethod) {
          pixel.callMethod(...args);
        } else {
          pixel?.queue?.push(args);
        }
      };
      pixel.queue = queue;
      pixel.push = pixel;
      pixel.loaded = true;
      pixel.version = "2.0";
      window.fbq = pixel;
      window._fbq = pixel;

      const script = document.createElement("script");
      script.async = true;
      script.src = "https://connect.facebook.net/en_US/fbevents.js";
      script.id = "meta-pixel-script";
      document.head.appendChild(script);

      pixel("init", PIXEL_ID);
      pixel("consent", "grant");
    } else {
      pixel("consent", "grant");
    }

    if (lastTrackedPath.current === pathname) return;
    lastTrackedPath.current = pathname;
    pixel("track", "PageView");
  }, [consent, pathname]);

  const chooseConsent = (choice: "granted" | "denied") => {
    localStorage.setItem(CONSENT_STORAGE_KEY, choice);
    setConsent(choice);
  };

  const text = copy[language];

  return (
    <>
      {(consent === "granted" || consent === "denied") && (
        <button
          type="button"
          onClick={() => setConsent("pending")}
          className="fixed bottom-4 right-4 z-[100] rounded-full border border-white/20 bg-slate-950 px-4 py-2 text-sm text-white shadow-lg"
        >
          {text.settings}
        </button>
      )}
      {(consent === "pending" || consent === "unset") && (
        <section
          aria-label={text.settings}
          className="fixed inset-x-0 bottom-0 z-[101] border-t border-white/15 bg-slate-950/95 p-4 text-white shadow-2xl backdrop-blur sm:inset-x-4 sm:bottom-4 sm:mx-auto sm:max-w-3xl sm:rounded-2xl sm:border"
        >
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm leading-6">{text.message}</p>
            <div className="flex shrink-0 gap-2">
              <button
                type="button"
                onClick={() => chooseConsent("denied")}
                className="rounded-lg border border-white/25 px-4 py-2 text-sm font-medium hover:bg-white/10"
              >
                {text.reject}
              </button>
              <button
                type="button"
                onClick={() => chooseConsent("granted")}
                className="rounded-lg bg-cyan-600 px-4 py-2 text-sm font-semibold hover:bg-cyan-500"
              >
                {text.accept}
              </button>
            </div>
          </div>
        </section>
      )}
    </>
  );
}
