import React from 'react';
import { Typography, Space } from 'antd';
import RegulationUpload from '../components/RegulationUpload';

const { Title } = Typography;

const RegulationUploadPage: React.FC = () => {
  return (
    <div style={{ padding: '24px' }}>
      <Space direction="vertical" style={{ width: '100%' }} size="large">
        <div>
          <Title level={2}>法律法规文档上传</Title>
          <Typography.Text type="secondary">
            上传和管理法律法规文档，为合规检查提供标准依据
          </Typography.Text>
        </div>
        
        <RegulationUpload 
          onUploadSuccess={() => {
            // 可以在这里添加上传成功后的回调处理
            console.log('法规文档上传成功');
          }}
        />
      </Space>
    </div>
  );
};

export default RegulationUploadPage;




























