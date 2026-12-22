```tsx
export default function PrivacyPolicyPage() {
  return (
    <main className="min-h-screen bg-[#070a14] px-4 py-10 text-slate-100 sm:px-8">
      <div className="mx-auto max-w-4xl rounded-2xl border border-white/10 bg-[#10192d] p-6 sm:p-10">
        <div className="mb-8">
          <a
            href="https://ai.kpspoint.com"
            className="text-sm text-cyan-400 hover:text-cyan-300"
          >
            ← Back to KPS POINT AI Studio
          </a>

          <h1 className="mt-6 text-3xl font-bold sm:text-4xl">
            Privacy Policy
          </h1>

          <p className="mt-3 text-sm text-slate-400">
            Last Updated: December 22, 2026
          </p>
        </div>

        <div className="space-y-7 text-sm leading-7 text-slate-300">
          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              1. Introduction
            </h2>
            <p>
              KPS POINT AI Studio, operated by KPS Point, respects your
              privacy and is committed to protecting your personal data.
              This Privacy Policy explains how we collect, use, store,
              process, and protect information when you access or use
              https://ai.kpspoint.com and its AI services.
            </p>
            <p className="mt-2">
              This Policy is intended to comply with applicable Indian
              laws, including the Digital Personal Data Protection Act,
              2023 (DPDP Act), and applicable rules, as and when their
              provisions become effective.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              2. Information We Collect
            </h2>
            <p>We may collect the following categories of information:</p>
            <ul className="mt-2 list-disc space-y-2 pl-5">
              <li>
                <strong>Account Information:</strong> Email address and
                authentication details used to create and access your account.
              </li>
              <li>
                <strong>AI Inputs:</strong> Prompts, questions, messages,
                instructions, images, PDF files, and other content you
                submit to our AI tools.
              </li>
              <li>
                <strong>Conversation Data:</strong> Chat history,
                conversation identifiers, and AI responses associated
                with your account.
              </li>
              <li>
                <strong>Credits and Recharge Information:</strong> Credit
                balance, recharge amount, UPI transaction reference
                (UTR), payment verification status, and related records.
              </li>
              <li>
                <strong>Technical Information:</strong> Information such
                as browser type, device information, IP address, and
                usage logs where collected by our infrastructure or
                service providers.
              </li>
            </ul>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              3. How We Use Your Information
            </h2>
            <p>We use information for purposes including:</p>
            <ul className="mt-2 list-disc space-y-2 pl-5">
              <li>Creating and managing user accounts.</li>
              <li>Providing AI Chat, Image Studio, Video Studio, and other services.</li>
              <li>Processing prompts and uploaded files through AI providers.</li>
              <li>Maintaining chat history and account credits.</li>
              <li>Verifying UPI recharge transactions and preventing fraud.</li>
              <li>Providing customer support and responding to requests.</li>
              <li>Maintaining security, preventing misuse, and improving our services.</li>
              <li>Complying with applicable legal obligations.</li>
            </ul>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              4. AI Services and Third-Party Providers
            </h2>
            <p>
              KPS POINT AI Studio uses third-party technologies and
              providers to deliver its services. Depending on the tool
              you use, your prompts, files, or requests may be processed
              by providers such as Google Gemini, Replicate, KIE AI,
              fal.ai, or other AI service providers integrated into
              our platform.
            </p>
            <p className="mt-2">
              Authentication, database, and hosting services may include
              Supabase and our hosting infrastructure.
            </p>
            <p className="mt-2">
              These providers may process information according to their
              own privacy policies and terms. We encourage users to
              review the applicable third-party policies.
            </p>
            <p className="mt-2">
              Please avoid submitting passwords, banking credentials,
              highly sensitive personal information, or confidential
              information that is not necessary for your AI request.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              5. Payments and Credits
            </h2>
            <p>
              KPS POINT AI Studio may support credit recharges through
              UPI or other payment methods made available on the platform.
            </p>
            <p className="mt-2">
              For manual UPI verification, we may collect your recharge
              amount and UTR / transaction reference. Payment verification
              may be performed by an authorized administrator.
            </p>
            <p className="mt-2">
              We do not request your UPI PIN, bank password, or OTP for
              payment verification. Users should never share these
              credentials with us.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              6. Data Storage and Retention
            </h2>
            <p>
              Your account information, chat history, credits, and
              related records may be stored using our database and
              hosting providers.
            </p>
            <p className="mt-2">
              We retain personal data only for as long as reasonably
              necessary to provide our services, maintain account
              functionality, resolve disputes, prevent fraud, and
              comply with applicable legal requirements.
            </p>
            <p className="mt-2">
              AI-generated images, videos, or other outputs may be
              stored by the relevant AI provider or delivered through
              third-party URLs. Their retention may be governed by
              the provider's own policies.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              7. Data Sharing
            </h2>
            <p>
              We do not sell your personal information to third parties.
            </p>
            <p className="mt-2">
              Information may be shared with service providers who help
              us operate the platform, process AI requests, maintain
              infrastructure, verify payments, provide support, or
              comply with applicable laws.
            </p>
            <p className="mt-2">
              Information may also be disclosed when required by law,
              a valid legal process, or to protect the security and
              rights of KPS Point, users, or others.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              8. Security
            </h2>
            <p>
              We take reasonable technical and organizational measures
              to protect personal information against unauthorized
              access, disclosure, alteration, loss, or misuse.
            </p>
            <p className="mt-2">
              However, no internet-based service or electronic storage
              system can be guaranteed to be completely secure.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              9. Your Privacy Rights
            </h2>
            <p>
              Subject to applicable Indian law, you may have the right
              to request:
            </p>
            <ul className="mt-2 list-disc space-y-2 pl-5">
              <li>Access to information about the processing of your personal data.</li>
              <li>Correction or updating of inaccurate personal information.</li>
              <li>Deletion of personal data where legally applicable.</li>
              <li>Withdrawal of consent where processing is based on consent.</li>
              <li>Submission of a privacy complaint or grievance.</li>
            </ul>
            <p className="mt-2">
              To exercise these rights, contact us using the details
              provided in the Contact section below.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              10. Children's Privacy
            </h2>
            <p>
              Our services are not intended for children who are below
              the age permitted to independently provide consent under
              applicable law. Where required, parental or guardian
              consent must be obtained before processing a child's
              personal data.
            </p>
            <p className="mt-2">
              If you believe that a child's personal information has
              been provided to us without appropriate consent, please
              contact us.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              11. Cookies and Local Storage
            </h2>
            <p>
              Our website and service providers may use cookies,
              browser storage, or similar technologies for authentication,
              language preferences, security, and essential functionality.
            </p>
            <p className="mt-2">
              Your browser settings may allow you to manage or disable
              certain cookies or storage technologies. Some features
              may not function correctly if essential technologies
              are disabled.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              12. Changes to This Privacy Policy
            </h2>
            <p>
              We may update this Privacy Policy from time to time to
              reflect changes in our services, technology, or applicable
              laws. The updated version will be published on this page
              with a revised Last Updated date.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              13. Contact and Grievances
            </h2>
            <p>
              For privacy-related questions, requests, or complaints,
              please contact:
            </p>
            <div className="mt-3 rounded-xl border border-white/10 bg-[#070a14] p-4">
              <p className="font-semibold text-white">KPS Point</p>
              <p>Email: contact@kpspoint.com</p>
              <p>Website: https://kpspoint.com</p>
              <p>AI Studio: https://ai.kpspoint.com</p>
              <p>Location: Kerala, India</p>
            </div>
            <p className="mt-3">
              Please include sufficient details about your request
              so that we can verify and respond appropriately.
            </p>
          </section>

          <section>
            <h2 className="mb-2 text-lg font-semibold text-white">
              14. Applicable Law
            </h2>
            <p>
              This Privacy Policy is intended to be governed by the
              applicable laws of India, including applicable data
              protection and privacy legislation.
            </p>
          </section>

          <div className="border-t border-white/10 pt-5 text-xs text-slate-500">
            © KPS POINT. All rights reserved.
          </div>
        </div>
      </div>
    </main>
  );
}
```
