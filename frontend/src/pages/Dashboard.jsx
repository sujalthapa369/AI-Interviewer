import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { CheckCircle2, Circle, Star, MessageSquare } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const Dashboard = () => {
  const { user, token } = useAuth();
  const [stats, setStats] = useState({
    totalTasks: 0,
    completedTasks: 0,
    importantTasks: 0,
    activeInterview: false
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const [tasksRes, sessionRes] = await Promise.all([
        axios.get(`${API}/tasks`, {
          headers: { Authorization: `Bearer ${token}` }
        }),
        axios.get(`${API}/sessions/active`, {
          headers: { Authorization: `Bearer ${token}` }
        })
      ]);

      const tasks = tasksRes.data;
      setStats({
        totalTasks: tasks.length,
        completedTasks: tasks.filter(t => t.done).length,
        importantTasks: tasks.filter(t => t.important).length,
        activeInterview: !!sessionRes.data
      });
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-100 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-8" data-testid="dashboard-greeting">
          <h1 className="text-4xl font-bold text-slate-800 mb-2">Welcome back, {user?.username}! 👋</h1>
          <p className="text-slate-600">Here's an overview of your progress</p>
        </div>

        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <Card className="bg-white/80 backdrop-blur-sm border-slate-200 hover:shadow-lg transition-all" data-testid="dashboard-total-tasks-card">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-slate-600">Total Tasks</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center space-x-4">
                  <div className="p-3 bg-blue-100 rounded-lg">
                    <Circle className="h-6 w-6 text-blue-600" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-800" data-testid="total-tasks-count">{stats.totalTasks}</p>
                    <p className="text-sm text-slate-500">Tasks created</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/80 backdrop-blur-sm border-slate-200 hover:shadow-lg transition-all" data-testid="dashboard-completed-tasks-card">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-slate-600">Completed</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center space-x-4">
                  <div className="p-3 bg-green-100 rounded-lg">
                    <CheckCircle2 className="h-6 w-6 text-green-600" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-800" data-testid="completed-tasks-count">{stats.completedTasks}</p>
                    <p className="text-sm text-slate-500">Tasks done</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/80 backdrop-blur-sm border-slate-200 hover:shadow-lg transition-all" data-testid="dashboard-important-tasks-card">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-slate-600">Important</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center space-x-4">
                  <div className="p-3 bg-amber-100 rounded-lg">
                    <Star className="h-6 w-6 text-amber-600" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-800" data-testid="important-tasks-count">{stats.importantTasks}</p>
                    <p className="text-sm text-slate-500">Priority tasks</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/80 backdrop-blur-sm border-slate-200 hover:shadow-lg transition-all" data-testid="dashboard-interview-status-card">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-slate-600">Interview</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center space-x-4">
                  <div className={`p-3 rounded-lg ${stats.activeInterview ? 'bg-purple-100' : 'bg-slate-100'}`}>
                    <MessageSquare className={`h-6 w-6 ${stats.activeInterview ? 'text-purple-600' : 'text-slate-400'}`} />
                  </div>
                  <div>
                    <p className="text-xl font-bold text-slate-800" data-testid="interview-status">
                      {stats.activeInterview ? 'Active' : 'No Session'}
                    </p>
                    <p className="text-sm text-slate-500">Interview status</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
};