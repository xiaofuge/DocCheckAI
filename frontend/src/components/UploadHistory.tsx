import React, { useState, useEffect } from 'react';
import {
  Table,
  Tag,
  Button,
  Modal,
  Progress,
  Select,
  Pagination,
  Row,
  Col,
  Card,
  Statistic,
  Space,
  Tooltip,
  message,
  Typography,
  Descriptions,
  Empty,
  Popconfirm
} from 'antd';
import {
  ReloadOutlined,
  DeleteOutlined,
  EyeOutlined,
  DownloadOutlined
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

const { Title, Text } = Typography;
const { Option } = Select;

interface UploadRecord {
  id: string;
  document_id: string;
  document_type: 'regulation' | 'manual';
  filename: string;
  file_size: number;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  total_chunks: number;
  processed_chunks: number;
  error_message?: string;
  success_message?: string;
  created_at: string;
  updated_at: string;
  started_at?: string;
  completed_at?: string;
}

interface UploadStatistics {
  status_statistics: Array<{ status: string; count: number }>;
  type_statistics: Array<{ type: string; count: number }>;
  recent_uploads: number;
  total_uploads: number;
}

const UploadHistory: React.FC = () => {
  const [records, setRecords] = useState<UploadRecord[]>([]);
  const [statistics, setStatistics] = useState<UploadStatistics | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState<UploadRecord | null>(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  
  // 过滤和分页状态
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [typeFilter, setTypeFilter] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalRecords, setTotalRecords] = useState(0);
  
  const pageSize = 10;

  // 安全解析响应为 JSON，若为非 JSON 则抛出可读错误
  const parseJsonSafe = async (response: Response) => {
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      return response.json();
    }
    const text = await response.text();
    throw new Error(text || response.statusText || '非 JSON 响应');
  };

  // 获取上传历史
  const fetchUploadHistory = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        limit: pageSize.toString(),
        offset: ((currentPage - 1) * pageSize).toString(),
      });
      
      if (statusFilter) params.append('status', statusFilter);
      if (typeFilter) params.append('document_type', typeFilter);
      
      const response = await fetch(`/api/vector/upload-history?${params}`);
      const data = await parseJsonSafe(response);
      if (!response.ok) {
        const detail = (data && (data.detail || data.message)) || response.statusText;
        throw new Error(detail || `HTTP ${response.status}`);
      }
      setRecords(data.records || []);
      setTotalRecords(data.total || 0);
    } catch (error) {
      const errMsg = error instanceof Error ? error.message : String(error);
      message.error('获取上传历史失败: ' + errMsg);
    }
    setLoading(false);
  };

  // 获取统计信息
  const fetchStatistics = async () => {
    try {
      const response = await fetch('/api/vector/upload-statistics');
      const data = await parseJsonSafe(response);
      if (!response.ok) {
        const detail = (data && (data.detail || data.message)) || response.statusText;
        throw new Error(detail || `HTTP ${response.status}`);
      }
      setStatistics(data);
    } catch (error) {
      const errMsg = error instanceof Error ? error.message : String(error);
      console.error('获取统计信息失败:', errMsg);
    }
  };

  // 删除记录
  const handleDeleteRecord = async (recordId: string) => {
    try {
      const response = await fetch(`/api/vector/upload-history/${recordId}`, {
        method: 'DELETE'
      });
      
      if (response.ok) {
        message.success('记录删除成功');
        fetchUploadHistory();
        fetchStatistics();
      } else {
        message.error('删除记录失败');
      }
    } catch (error) {
      message.error('删除记录失败: ' + error);
    }
  };

  // 查看详情
  const handleViewDetail = async (recordId: string) => {
    try {
      const response = await fetch(`/api/vector/upload-history/${recordId}`);
      const data = await response.json();
      
      if (response.ok) {
        setSelectedRecord(data);
        setDetailModalVisible(true);
      }
    } catch (error) {
      message.error('获取详情失败: ' + error);
    }
  };

  useEffect(() => {
    fetchUploadHistory();
    fetchStatistics();
  }, [currentPage, statusFilter, typeFilter]);

  // 状态颜色映射
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'processing': return 'processing';
      case 'failed': return 'error';
      case 'cancelled': return 'default';
      default: return 'default';
    }
  };

  // 状态标签映射
  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'pending': return '等待中';
      case 'processing': return '处理中';
      case 'completed': return '已完成';
      case 'failed': return '失败';
      case 'cancelled': return '已取消';
      default: return status;
    }
  };

  // 文档类型标签映射
  const getTypeLabel = (type: string) => {
    switch (type) {
      case 'regulation': return '法规文档';
      case 'manual': return '说明书';
      default: return type;
    }
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // 格式化时间
  const formatDateTime = (dateStr: string) => {
    return new Date(dateStr).toLocaleString('zh-CN');
  };

  // 表格列定义
  const columns: ColumnsType<UploadRecord> = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      ellipsis: true,
      render: (text) => (
        <Tooltip title={text}>
          <Text>{text}</Text>
        </Tooltip>
      ),
    },
    {
      title: '类型',
      dataIndex: 'document_type',
      key: 'document_type',
      render: (type) => (
        <Tag color={type === 'regulation' ? 'blue' : 'green'}>
          {getTypeLabel(type)}
        </Tag>
      ),
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size) => formatFileSize(size || 0),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => (
        <Tag color={getStatusColor(status)}>
          {getStatusLabel(status)}
        </Tag>
      ),
    },
    {
      title: '进度',
      dataIndex: 'progress',
      key: 'progress',
      render: (progress, record) => (
        <div style={{ minWidth: 120 }}>
          <Progress percent={progress} size="small" />
          {record.total_chunks > 0 && (
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.processed_chunks}/{record.total_chunks} 块
            </Text>
          )}
        </div>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => formatDateTime(time),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="small">
          <Tooltip title="查看详情">
            <Button
              type="text"
              icon={<EyeOutlined />}
              onClick={() => handleViewDetail(record.id)}
            />
          </Tooltip>
          <Popconfirm
            title="确定要删除这条记录吗？"
            onConfirm={() => handleDeleteRecord(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Tooltip title="删除记录">
              <Button type="text" danger icon={<DeleteOutlined />} />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Title level={2}>上传历史管理</Title>

      {/* 统计信息卡片 */}
      {statistics && (
        <Row gutter={16} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic
                title="总上传数"
                value={statistics.total_uploads}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="最近24小时"
                value={statistics.recent_uploads}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="成功率"
                value={
                  statistics.total_uploads > 0 
                    ? Math.round((statistics.status_statistics.find(s => s.status === 'completed')?.count || 0) / statistics.total_uploads * 100)
                    : 0
                }
                suffix="%"
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="处理中"
                value={statistics.status_statistics.find(s => s.status === 'processing')?.count || 0}
                valueStyle={{ color: '#faad14' }}
              />
            </Card>
          </Col>
        </Row>
      )}

      {/* 过滤器和操作按钮 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col>
          <Select
            placeholder="状态过滤"
            style={{ width: 120 }}
            value={statusFilter}
            onChange={(value) => {
              setStatusFilter(value);
              setCurrentPage(1);
            }}
            allowClear
          >
            <Option value="pending">等待中</Option>
            <Option value="processing">处理中</Option>
            <Option value="completed">已完成</Option>
            <Option value="failed">失败</Option>
            <Option value="cancelled">已取消</Option>
          </Select>
        </Col>
        <Col>
          <Select
            placeholder="类型过滤"
            style={{ width: 120 }}
            value={typeFilter}
            onChange={(value) => {
              setTypeFilter(value);
              setCurrentPage(1);
            }}
            allowClear
          >
            <Option value="regulation">法规文档</Option>
            <Option value="manual">说明书</Option>
          </Select>
        </Col>
        <Col>
          <Button
            icon={<ReloadOutlined />}
            onClick={() => {
              fetchUploadHistory();
              fetchStatistics();
            }}
            loading={loading}
          >
            刷新
          </Button>
        </Col>
      </Row>

      {/* 上传历史表格 */}
      <Table
        columns={columns}
        dataSource={records}
        rowKey="id"
        loading={loading}
        pagination={false}
        locale={{
          emptyText: <Empty description="暂无上传记录" />
        }}
      />

      {/* 分页 */}
      <div style={{ textAlign: 'center', marginTop: 16 }}>
        <Pagination
          current={currentPage}
          total={totalRecords}
          pageSize={pageSize}
          onChange={setCurrentPage}
          showSizeChanger={false}
          showQuickJumper
          showTotal={(total, range) => 
            `第 ${range[0]}-${range[1]} 条，共 ${total} 条记录`
          }
        />
      </div>

      {/* 详情模态框 */}
      <Modal
        title="上传详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>
        ]}
        width={800}
      >
        {selectedRecord && (
          <Descriptions bordered column={2}>
            <Descriptions.Item label="文件名" span={2}>
              {selectedRecord.filename}
            </Descriptions.Item>
            <Descriptions.Item label="文档ID">
              {selectedRecord.document_id}
            </Descriptions.Item>
            <Descriptions.Item label="文档类型">
              <Tag color={selectedRecord.document_type === 'regulation' ? 'blue' : 'green'}>
                {getTypeLabel(selectedRecord.document_type)}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="文件大小">
              {formatFileSize(selectedRecord.file_size || 0)}
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={getStatusColor(selectedRecord.status)}>
                {getStatusLabel(selectedRecord.status)}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="进度" span={2}>
              <Progress percent={selectedRecord.progress} />
              <div style={{ marginTop: 8 }}>
                <Text type="secondary">
                  已处理: {selectedRecord.processed_chunks}/{selectedRecord.total_chunks} 块
                </Text>
              </div>
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {formatDateTime(selectedRecord.created_at)}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {formatDateTime(selectedRecord.updated_at)}
            </Descriptions.Item>
            {selectedRecord.started_at && (
              <Descriptions.Item label="开始处理时间">
                {formatDateTime(selectedRecord.started_at)}
              </Descriptions.Item>
            )}
            {selectedRecord.completed_at && (
              <Descriptions.Item label="完成时间">
                {formatDateTime(selectedRecord.completed_at)}
              </Descriptions.Item>
            )}
            {selectedRecord.error_message && (
              <Descriptions.Item label="错误信息" span={2}>
                <Text type="danger">{selectedRecord.error_message}</Text>
              </Descriptions.Item>
            )}
            {selectedRecord.success_message && (
              <Descriptions.Item label="成功信息" span={2}>
                <Text type="success">{selectedRecord.success_message}</Text>
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default UploadHistory;