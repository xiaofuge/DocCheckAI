import React, { useState, useEffect } from 'react';
import { Table, Tag, Card, Button, Space, message, Modal } from 'antd';
import { EyeOutlined, FileTextOutlined, BookOutlined } from '@ant-design/icons';
import { documentAPI, Document } from '../services/api';
import { ColumnsType } from 'antd/es/table';

interface DocumentListProps {
  refreshTrigger?: number;
  onDocumentSelect?: (document: Document) => void;
  selectable?: boolean;
  documentType?: 'regulation' | 'manual' | 'all';
}

const DocumentList: React.FC<DocumentListProps> = ({ 
  refreshTrigger, 
  onDocumentSelect,
  selectable = false,
  documentType = 'all'
}) => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([]);
  const [previewVisible, setPreviewVisible] = useState(false);
  const [previewContent, setPreviewContent] = useState('');
  const [previewTitle, setPreviewTitle] = useState('');

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const response = await documentAPI.list();
      const data = response as unknown as Document[];
      let filteredData = data;
      
      if (documentType !== 'all') {
        filteredData = data.filter((doc: Document) => doc.document_type === documentType);
      }
      
      setDocuments(filteredData);
    } catch (error: any) {
      console.error('Load documents error:', error);
      message.error('加载文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, [refreshTrigger, documentType]);

  const handlePreview = async (document: Document) => {
    try {
      const response = await documentAPI.get(document.id);
      const docDetail = response as unknown as Document;
      setPreviewTitle(docDetail.filename);
      setPreviewContent(docDetail.content || '暂无内容');
      setPreviewVisible(true);
    } catch (error: any) {
      message.error('获取文档内容失败');
    }
  };

  const getStatusTag = (status: string) => {
    const statusMap: { [key: string]: { color: string; text: string } } = {
      uploaded: { color: 'blue', text: '已上传' },
      processing: { color: 'orange', text: '处理中' },
      processed: { color: 'green', text: '已处理' },
      error: { color: 'red', text: '处理失败' }
    };
    
    const statusInfo = statusMap[status] || { color: 'default', text: status };
    return <Tag color={statusInfo.color}>{statusInfo.text}</Tag>;
  };

  const getTypeIcon = (type: string) => {
    return type === 'regulation' ? <BookOutlined /> : <FileTextOutlined />;
  };

  const getTypeTag = (type: string) => {
    return type === 'regulation' 
      ? <Tag color="purple">法规文书</Tag>
      : <Tag color="blue">产品说明书</Tag>;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const columns: ColumnsType<Document> = [
    {
      title: '文档名称',
      dataIndex: 'filename',
      key: 'filename',
      render: (text: string, record: Document) => (
        <Space>
          {getTypeIcon(record.document_type)}
          <span>{text}</span>
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'document_type',
      key: 'document_type',
      render: (type: string) => getTypeTag(type),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status),
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size: number) => formatFileSize(size),
    },
    {
      title: '上传时间',
      dataIndex: 'upload_time',
      key: 'upload_time',
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record: Document) => (
        <Space size="middle">
          <Button 
            type="link" 
            icon={<EyeOutlined />} 
            onClick={() => handlePreview(record)}
          >
            预览
          </Button>
          {selectable && onDocumentSelect && (
            <Button 
              type="link" 
              onClick={() => onDocumentSelect(record)}
            >
              选择
            </Button>
          )}
        </Space>
      ),
    },
  ];

  const rowSelection = selectable ? {
    selectedRowKeys,
    onChange: (newSelectedRowKeys: React.Key[]) => {
      setSelectedRowKeys(newSelectedRowKeys);
    },
  } : undefined;

  return (
    <>
      <Card 
        title={
          <Space>
            <span>文档列表</span>
            {documentType === 'regulation' && <Tag color="purple">法规文书</Tag>}
            {documentType === 'manual' && <Tag color="blue">产品说明书</Tag>}
          </Space>
        }
        extra={
          <Button onClick={loadDocuments} loading={loading}>
            刷新
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={documents}
          rowKey="id"
          loading={loading}
          rowSelection={rowSelection}
          pagination={{
            total: documents.length,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 个文档`,
          }}
        />
      </Card>

      <Modal
        title={`文档预览 - ${previewTitle}`}
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={[
          <Button key="close" onClick={() => setPreviewVisible(false)}>
            关闭
          </Button>
        ]}
        width={800}
      >
        <div style={{ 
          maxHeight: '60vh', 
          overflow: 'auto', 
          padding: '16px',
          backgroundColor: '#fafafa',
          border: '1px solid #d9d9d9',
          borderRadius: '6px',
          whiteSpace: 'pre-wrap',
          fontFamily: 'monospace'
        }}>
          {previewContent}
        </div>
      </Modal>
    </>
  );
};

export default DocumentList;





