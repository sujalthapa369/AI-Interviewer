import React, { useEffect, useState, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { Card, CardContent } from '../components/ui/card';
import { toast } from 'sonner';
import { Play, Send, CheckCircle } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const Interview = () => {
  const { token } = useAuth();
  const [session, setSession] = useState(null);
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    checkActiveSession();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [session]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const checkActiveSession = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API}/sessions/active`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setSession(response.data);
    } catch (error) {
      console.error('Failed to check session:', error);
    } finally {
      setLoading(false);
    }
  };

  const startSession = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/sessions/start`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setSession(response.data);
      toast.success('Interview session started!');
    } catch (error) {
      toast.error('Failed to start session');
    } finally {
      setLoading(false);
    }
  };

  const submitAnswer = async () => {
    if (!answer.trim()) {
      toast.error('Please provide an answer');
      return;
    }

    setSubmitting(true);
    try {
      const response = await axios.post(
        `${API}/sessions/answer`,
        { answer },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setSession(response.data);
      setAnswer('');
      
      if (!response.data.is_active) {
        toast.success('Interview completed!');
      }
    } catch (error) {
      toast.error('Failed to submit answer');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-100 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (!session) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-100 flex items-center justify-center px-4">
        <div className="text-center">
          <div className="inline-flex items-center justify-center w-20 h-20 bg-blue-100 rounded-full mb-6">
            <Play className="h-10 w-10 text-blue-600" />
          </div>
          <h1 className="text-4xl font-bold text-slate-800 mb-4" data-testid="interview-welcome-title">Start Your Interview</h1>
          <p className="text-slate-600 mb-8 max-w-md mx-auto">
            Begin your AI-powered technical interview session. Answer questions and receive instant feedback.
          </p>
          <Button 
            onClick={startSession} 
            className="bg-blue-600 hover:bg-blue-700 text-lg px-8 py-6"
            disabled={loading}
            data-testid="start-interview-button"
          >
            <Play className="h-5 w-5 mr-2" />
            Start Interview Session
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-100 py-8">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-6">
          <h1 className="text-4xl font-bold text-slate-800 mb-2" data-testid="interview-session-title">Interview Session</h1>
          <p className="text-slate-600">
            {session.is_active ? 'Answer the questions below' : 'Session Completed'}
          </p>
        </div>

        <div className="space-y-4 mb-6" data-testid="interview-chat-container">
          {/* Current Question */}
          <Card className="bg-white/80 backdrop-blur-sm border-slate-200">
            <CardContent className="pt-6">
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                  <span className="text-blue-600 font-semibold text-sm">AI</span>
                </div>
                <div className="flex-1">
                  <p className="text-slate-800 leading-relaxed" data-testid="current-question">{session.current_question}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Previous Answer and Evaluation */}
          {session.user_answer && (
            <>
              <Card className="bg-blue-50/50 backdrop-blur-sm border-blue-200">
                <CardContent className="pt-6">
                  <div className="flex items-start space-x-3">
                    <div className="flex-shrink-0 w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center">
                      <span className="text-white font-semibold text-sm">You</span>
                    </div>
                    <div className="flex-1">
                      <p className="text-slate-800 leading-relaxed" data-testid="user-answer">{session.user_answer}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {session.ai_evaluation && (
                <Card className="bg-green-50/50 backdrop-blur-sm border-green-200">
                  <CardContent className="pt-6">
                    <div className="flex items-start space-x-3">
                      <div className="flex-shrink-0 w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                        <CheckCircle className="h-4 w-4 text-green-600" />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium text-green-800 mb-1">Evaluation</p>
                        <p className="text-slate-700 leading-relaxed" data-testid="ai-evaluation">{session.ai_evaluation}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
            </>
          )}

          <div ref={messagesEndRef} />
        </div>

        {session.is_active ? (
          <Card className="bg-white/80 backdrop-blur-sm border-slate-200">
            <CardContent className="pt-6">
              <div className="space-y-4">
                <Textarea
                  placeholder="Type your answer here..."
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  rows={5}
                  className="resize-none"
                  data-testid="answer-input"
                />
                <Button
                  onClick={submitAnswer}
                  className="w-full bg-blue-600 hover:bg-blue-700"
                  disabled={submitting || !answer.trim()}
                  data-testid="submit-answer-button"
                >
                  {submitting ? (
                    'Submitting...'
                  ) : (
                    <>
                      <Send className="h-4 w-4 mr-2" />
                      Submit Answer
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <Card className="bg-green-50/80 backdrop-blur-sm border-green-200" data-testid="interview-completed-card">
            <CardContent className="pt-6">
              <div className="text-center">
                <CheckCircle className="h-12 w-12 text-green-600 mx-auto mb-4" />
                <h3 className="text-xl font-semibold text-slate-800 mb-2">Interview Completed!</h3>
                <p className="text-slate-600 mb-4">Thank you for participating in the interview session.</p>
                <Button onClick={startSession} className="bg-blue-600 hover:bg-blue-700" data-testid="start-new-interview-button">
                  <Play className="h-4 w-4 mr-2" />
                  Start New Session
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
};