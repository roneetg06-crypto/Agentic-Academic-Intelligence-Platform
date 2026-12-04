import { ChatLauncher } from '../chat/ChatLauncher';
import { useAuth } from '../../context/AuthContext';
import { Footer } from './Footer';
import { Header } from './Header';

export function AppShell({ children }) {
  const { user } = useAuth();
  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <Header />
      <main className="page-fade mx-auto w-full max-w-[1200px] flex-1 px-6 py-8">
        {children}
      </main>
      {user && <ChatLauncher />}
      <Footer />
    </div>
  );
}
