import React, { useState } from 'react';
import { Layout, Menu, Typography, Space, Divider } from 'antd';
import { 
  FileTextOutlined, 
  CheckCircleOutlined, 
  HistoryOutlined,
  UploadOutlined,
  SafetyOutlined,
  BookOutlined,
} from '@ant-design/icons';
import DocumentUpload from '../components/DocumentUpload';
import RegulationUpload from '../components/RegulationUpload';
import DocumentList from '../components/DocumentList';
import ComplianceChecker from '../components/ComplianceChecker';
import ComplianceHistory from '../components/ComplianceHistory';

const { Header, Content, Sider } = Layout;
const { Title } = Typography;

type MenuKey = 'upload' | 'regulation' | 'documents' | 'check' | 'history';

const HomePage: React.FC = () => {
  const [selectedKey, setSelectedKey] = useState<MenuKey>('regulation');
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const handleUploadSuccess = () => {
    setRefreshTrigger(prev => prev + 1);
  };

  const handleCheckComplete = () => {
    setRefreshTrigger(prev => prev + 1);
  };

  const menuItems = [
    {
      key: 'regulation',
      icon: <BookOutlined />,
      label: '法规文档管理',
    },
    {
      key: 'upload',
      icon: <UploadOutlined />,
      label: '产品说明书上传',
    },
    {
      key: 'check',
      icon: <SafetyOutlined />,
      label: '合规检查',
    },
    {
      key: 'documents',
      icon: <FileTextOutlined />,
      label: '文档管理',
    },
    {
      key: 'history',
      icon: <HistoryOutlined />,
      label: '检查历史',
    },
  ];

  const renderContent = () => {
    switch (selectedKey) {
      case 'regulation':
        return <RegulationUpload onUploadSuccess={handleUploadSuccess} />;
      case 'check':
        return <ComplianceChecker onCheckComplete={handleCheckComplete} />;
      case 'upload':
        return <DocumentUpload onUploadSuccess={handleUploadSuccess} />;
      case 'documents':
        return <DocumentList refreshTrigger={refreshTrigger} />;
      case 'history':
        return <ComplianceHistory refreshTrigger={refreshTrigger} />;
      default:
        return <RegulationUpload onUploadSuccess={handleUploadSuccess} />;
    }
  };

  const getPageTitle = () => {
    const titleMap: Record<MenuKey, string> = {
      regulation: '法规文档管理',
      check: '合规检查',
      upload: '产品说明书上传',
      documents: '文档管理',
      history: '检查历史',
    };
    return titleMap[selectedKey] || '法规文档管理';
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#fff', padding: '0 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <Space align="center" style={{ height: '100%' }}>
          <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
            QAAI - 智能合规检查系统
          </Title>
          <Divider type="vertical" style={{ height: '30px' }} />
          <span style={{ color: '#666' }}>产品说明书法规合规检查</span>
        </Space>
      </Header>
      
      <Layout>
        <Sider 
          width={240} 
          style={{ background: '#fff', boxShadow: '2px 0 8px rgba(0,0,0,0.1)' }}
        >
          <Menu
            mode="inline"
            selectedKeys={[selectedKey]}
            style={{ height: '100%', borderRight: 0, paddingTop: 16 }}
            items={menuItems}
            onClick={({ key }) => setSelectedKey(key as MenuKey)}
          />
        </Sider>
        
        <Layout style={{ padding: '24px' }}>
          <Content style={{ background: '#f0f2f5', minHeight: 'calc(100vh - 112px)' }}>
            <div style={{ marginBottom: 16 }}>
              <Title level={2} style={{ margin: 0 }}>
                {getPageTitle()}
              </Title>
            </div>
            {renderContent()}
          </Content>
        </Layout>
      </Layout>
    </Layout>
  );
};

export default HomePage;





