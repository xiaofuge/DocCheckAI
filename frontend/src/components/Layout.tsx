import React from 'react';
import { Layout as AntLayout, Menu, Typography } from 'antd';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  DashboardOutlined,
  FileSearchOutlined,
  HistoryOutlined,
  FileAddOutlined,
  CloudUploadOutlined,
} from '@ant-design/icons';

const { Header, Sider, Content } = AntLayout;
const { Title } = Typography;

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: '仪表板',
    },
    {
      key: '/regulation-upload',
      icon: <FileAddOutlined />,
      label: '法律法规文档上传',
    },
    {
      key: '/check',
      icon: <FileSearchOutlined />,
      label: '合规检查',
    },
    {
      key: '/history',
      icon: <HistoryOutlined />,
      label: '检查历史',
    },
    {
      key: '/upload-history',
      icon: <CloudUploadOutlined />,
      label: '上传历史',
    },
  ];

  const handleMenuClick = (key: string) => {
    navigate(key);
  };

  return (
    <AntLayout>
      <Sider width={200} theme="light">
        <div className="logo">
          QAAI系统
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => handleMenuClick(key)}
        />
      </Sider>
      <AntLayout>
        <Header style={{ background: '#fff', padding: '0 24px' }}>
          <Title level={3} style={{ margin: 0, lineHeight: '64px' }}>
            质量保证AI系统
          </Title>
        </Header>
        <Content>
          {children}
        </Content>
      </AntLayout>
    </AntLayout>
  );
};

export default Layout;




