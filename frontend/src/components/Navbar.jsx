import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import { LogOut, LayoutDashboard, ListChecks, MessageSquare } from 'lucide-react';

export const Navbar = () => {
  const { user, logout, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!isAuthenticated) return null;

  return (
    <nav className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-8">
            <Link to="/dashboard" className="text-xl font-semibold text-slate-800">
              InterviewAI
            </Link>
            
            <div className="hidden md:flex space-x-1">
              <Link to="/dashboard">
                <Button variant="ghost" size="sm" className="text-slate-600" data-testid="nav-dashboard-link">
                  <LayoutDashboard className="h-4 w-4 mr-2" />
                  Dashboard
                </Button>
              </Link>
              
              <Link to="/tasks">
                <Button variant="ghost" size="sm" className="text-slate-600" data-testid="nav-tasks-link">
                  <ListChecks className="h-4 w-4 mr-2" />
                  Tasks
                </Button>
              </Link>
              
              <Link to="/interview">
                <Button variant="ghost" size="sm" className="text-slate-600" data-testid="nav-interview-link">
                  <MessageSquare className="h-4 w-4 mr-2" />
                  Interview
                </Button>
              </Link>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            <span className="text-sm text-slate-600" data-testid="nav-username">Welcome, {user?.username}</span>
            <Button 
              onClick={handleLogout} 
              variant="outline" 
              size="sm"
              className="text-slate-700 hover:text-slate-900"
              data-testid="logout-button"
            >
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </div>
    </nav>
  );
};