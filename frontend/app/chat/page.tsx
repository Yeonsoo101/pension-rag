"use client";

import { useChat } from "@/hooks/useChat";
import { ChatWindow } from "@/components/chat/ChatWindow";
import { InputBar } from "@/components/chat/InputBar";
import { SessionSidebar } from "@/components/chat/SessionSidebar";
import type { Session } from "@/lib/types";

export default function ChatPage() {
  const { messages, sessionId, isLoading, error, sendMessage, loadSession, startNewChat } =
    useChat();

  const handleSelectSession = async (session: Session) => {
    await loadSession(session);
  };

  return (
    <div className="flex h-screen overflow-hidden">
      <SessionSidebar
        activeSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewChat={startNewChat}
      />
      <main className="flex flex-1 flex-col overflow-hidden">
        <ChatWindow messages={messages} isLoading={isLoading} error={error} />
        <InputBar onSend={sendMessage} isLoading={isLoading} />
      </main>
    </div>
  );
}
