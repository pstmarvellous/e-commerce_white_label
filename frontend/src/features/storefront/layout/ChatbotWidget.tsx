import React, { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { ChatMessageItem } from '../types';
import { Bot, Headphones, MessageSquare, Send, X } from 'lucide-react';

export const ChatbotWidget: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<ChatMessageItem[]>([
    {
      id: 'welcome',
      role: 'ASSISTANT',
      content:
        '👋 Hello! I am the CommerceForge AI Assistant. I can help you search products, track orders (e.g. ORD-...), check shipping and refund policies, or connect you with a human agent.',
      created_at: new Date().toISOString(),
    },
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
      if (!sessionId) {
        let key = localStorage.getItem('cf_chat_session_key');
        if (!key) {
          key = 'chat_' + Math.random().toString(36).substring(2, 15);
          localStorage.setItem('cf_chat_session_key', key);
        }
        storefrontApi.startChatSession(key).then((res) => {
          if (res?.session?.id) setSessionId(res.session.id);
        });
      }
    }
  }, [isOpen, sessionId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessageMutation = useMutation({
    mutationFn: (text: string) => storefrontApi.sendChatMessage(sessionId!, text),
    onSuccess: (res) => {
      if (res?.reply) {
        setMessages((prev) => [
          ...prev,
          {
            id: res.reply.id || String(Date.now()),
            role: 'ASSISTANT',
            content: res.reply.content,
            created_at: res.reply.created_at || new Date().toISOString(),
          },
        ]);
      }
    },
    onError: () => {
      setMessages((prev) => [
        ...prev,
        {
          id: String(Date.now()),
          role: 'ASSISTANT',
          content: 'Sorry, I encountered an issue connecting to our support service. Please try again.',
          created_at: new Date().toISOString(),
        },
      ]);
    },
  });

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim() || !sessionId || sendMessageMutation.isPending) return;

    const userText = inputText.trim();
    setInputText('');

    // Optimistically add user turn
    setMessages((prev) => [
      ...prev,
      {
        id: String(Date.now()),
        role: 'USER',
        content: userText,
        created_at: new Date().toISOString(),
      },
    ]);

    sendMessageMutation.mutate(userText);
  };

  return (
    <div className="fixed bottom-6 right-6 z-40">
      {/* Trigger Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="p-4 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white shadow-xl shadow-indigo-600/30 hover:scale-105 transition-all duration-200 flex items-center gap-2.5 font-semibold text-sm"
        >
          <Bot className="w-5 h-5" />
          <span className="hidden sm:inline">Ask AI Assistant</span>
        </button>
      )}

      {/* Floating Chat Modal */}
      {isOpen && (
        <div className="w-[360px] sm:w-[400px] h-[520px] bg-white rounded-3xl shadow-2xl border border-slate-200/80 flex flex-col overflow-hidden animate-in fade-in slide-in-from-bottom-5 duration-200">
          {/* Header */}
          <div className="p-4 bg-gradient-to-r from-indigo-600 to-indigo-700 text-white flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-full bg-white/20 backdrop-blur-md flex items-center justify-center font-bold text-sm">
                <Bot className="w-4 h-4" />
              </div>
              <div>
                <h4 className="text-sm font-bold">CommerceForge Support</h4>
                <span className="text-[10px] text-indigo-200 flex items-center gap-1 font-medium">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                  AI Customer Care Active
                </span>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 rounded-lg text-white/80 hover:text-white hover:bg-white/10 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50/50">
            {messages.map((m) => {
              const isUser = m.role === 'USER';
              return (
                <div key={m.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[85%] p-3 rounded-2xl text-xs leading-relaxed ${
                      isUser
                        ? 'bg-indigo-600 text-white rounded-tr-none shadow-sm'
                        : 'bg-white text-slate-800 border border-slate-200/80 rounded-tl-none shadow-sm'
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.content}</p>
                  </div>
                </div>
              );
            })}
            {sendMessageMutation.isPending && (
              <div className="flex justify-start">
                <div className="bg-white border border-slate-200/80 p-3 rounded-2xl rounded-tl-none text-xs text-slate-400 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce"></span>
                  <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce [animation-delay:0.2s]"></span>
                  <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce [animation-delay:0.4s]"></span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Prompt Suggestion Pills */}
          <div className="px-4 py-2 bg-white border-t border-slate-100 flex items-center gap-1.5 overflow-x-auto text-[11px] text-slate-500">
            <button
              type="button"
              onClick={() => {
                setInputText('What is your return policy?');
              }}
              className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-700 whitespace-nowrap transition"
            >
              Return Policy
            </button>
            <button
              type="button"
              onClick={() => {
                setInputText('Track my order status');
              }}
              className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-700 whitespace-nowrap transition"
            >
              Order Status
            </button>
            <button
              type="button"
              onClick={() => {
                setInputText('Connect me with a human agent');
              }}
              className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-700 whitespace-nowrap transition"
            >
              Human Agent
            </button>
          </div>

          {/* Message Input Box */}
          <form onSubmit={handleSend} className="p-3 bg-white border-t border-slate-100 flex items-center gap-2">
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Ask a question or enter order #..."
              className="flex-1 px-3.5 py-2 bg-slate-100 border border-transparent rounded-xl text-xs outline-none focus:bg-white focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition"
            />
            <button
              type="submit"
              disabled={!inputText.trim() || sendMessageMutation.isPending}
              className="p-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-40 transition shadow-sm"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
