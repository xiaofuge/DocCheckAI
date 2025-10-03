import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ConfigProvider, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import RegulationUploadPage from './pages/RegulationUploadPage';
import ComplianceCheck from './pages/ComplianceCheck';
import History from './pages/History';
import UploadHistory from './components/UploadHistory';
import './App.css';

const App: React.FC = () => {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: '#1890ff',
          borderRadius: 6,
        },
        algorithm: theme.defaultAlgorithm,
      }}
    >
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/regulation-upload" element={<RegulationUploadPage />} />
            <Route path="/check" element={<ComplianceCheck />} />
            <Route path="/history" element={<History />} />
            <Route path="/upload-history" element={<UploadHistory />} />
          </Routes>
        </Layout>
      </Router>
    </ConfigProvider>
  );
};

export default App;