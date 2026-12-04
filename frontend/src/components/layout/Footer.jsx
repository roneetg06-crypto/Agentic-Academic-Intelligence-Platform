import { Logo } from '../brand/Logo';

export function Footer() {
  return (
    <footer className="bg-navy-900 text-white/70">
      <div className="mx-auto grid max-w-[1200px] gap-6 px-6 py-8 md:grid-cols-2 md:items-center">
        <div className="space-y-2">
          <Logo size={32} variant="light" />
          <p className="text-xs text-white/70">
            Know the Rules. Track the Records. Lead the Recovery.
          </p>
        </div>

        <div className="flex flex-col items-start gap-2 text-xs md:items-end">
          <div className="flex gap-5">
            <a href="#terms" className="transition-colors hover:text-accent">
              Terms and Conditions
            </a>
            <a href="#privacy" className="transition-colors hover:text-accent">
              Privacy
            </a>
            <a href="#support" className="transition-colors hover:text-accent">
              Support
            </a>
          </div>
          <p className="text-white/50">
            © {new Date().getFullYear()} RRR AI Academic Management Platform.
          </p>
        </div>
      </div>
    </footer>
  );
}
