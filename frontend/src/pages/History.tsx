import React, { useEffect, useState } from 'react';
import {
  Card,
  Table,
  Tag,
  Button,
  Space,
  Input,
  DatePicker,
  Select,
  Typography,
  Modal,
  Descriptions,
  List,
  Progress,
} from 'antd';
import {
  EyeOutlined,
  DownloadOutlined,
  SearchOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';

const { Title } = Typography;
const { RangePicker } = DatePicker;
const { Option } = Select;

interface HistoryRecord {
  id: string;
  filename: string;
  upload_time: string;
  status: string;
  compliance_score: number;
  file_size: number;
  issues_count: number;
  details?: ComplianceDetails;
}

interface ComplianceDetails {
  overall_score: number;
  summary: string;
  issues: Array<{
    type: 'error' | 'warning' | 'info';
    category: string;
    description: string;
    page?: number;
    suggestion?: string;
  }>;
}

const History: React.FC = () => {
  const [data, setData] = useState<HistoryRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState<HistoryRecord | null>(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [filters, setFilters] = useState({
    filename: '',
    status: '',
    dateRange: null as any,
  });

  useEffect(() => {
    fetchHistoryData();
  }, []);

  const fetchHistoryData = async () => {
    setLoading(true);
    try {
      // 模拟API调用
      setTimeout(() => {
        const mockData: HistoryRecord[] = [
          {
            id: '1',
            filename: '产品说明书_v2.3.pdf',
            upload_time: '2024-01-15 14:30:00',
            status: 'completed',
            compliance_score: 85,
            file_size: 2.5,
            issues_count: 3,
            details: {
              overall_score: 85,
              summary: '文档整体符合合规要求，存在少量需要改进的地方。',
              issues: [
                {
                  type: 'warning',
                  category: '格式规范',
                  description: '技术参数表格格式不统一',
                  page: 5,
                  suggestion: '建议统一表格样式',
                },
                {
                  type: 'info',
                  category: '建议优化',
                  description: '可添加更详细的使用说明',
                  page: 8,
                },
              ],
            },
          },
          {
            id: '2',
            filename: '技术规格书_final.pdf',
            upload_time: '2024-01-15 13:45:00',
            status: 'completed',
            compliance_score: 92,
            file_size: 1.8,
            issues_count: 1,
          },
          {
            id: '3',
            filename: '用户手册_draft.pdf',
            upload_time: '2024-01-15 12:20:00',
            status: 'failed',
            compliance_score: 45,
            file_size: 3.2,
            issues_count: 8,
          },
          {
            id: '4',
            filename: '安装指南_v1.0.pdf',
            upload_time: '2024-01-14 16:15:00',
            status: 'completed',
            compliance_score: 78,
            file_size: 1.2,
            issues_count: 4,
          },
          {
            id: '5',
            filename: '维护手册_更新版.pdf',
            upload_time: '2024-01-14 11:30:00',
            status: 'processing',
            compliance_score: 0,
            file_size: 2.8,
            issues_count: 0,
          },
        ];
        setData(mockData);
        setLoading(false);
      }, 1000);
    } catch (error) {
      console.error('Failed to fetch history data:', error);
      setLoading(false);
    }
  };

  const getStatusTag = (status: string) => {
    switch (status) {
      case 'completed':
        return <Tag color="success">检查完成</Tag>;
      case 'failed':
        return <Tag color="error">检查失败</Tag>;
      case 'processing':
        return <Tag color="processing">处理中</Tag>;
      default:
        return <Tag>未知状态</Tag>;
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return '#52c41a';
    if (score >= 60) return '#faad14';
    return '#ff4d4f';
  };

  const handleViewDetails = (record: HistoryRecord) => {
    setSelectedRecord(record);
    setDetailModalVisible(true);
  };

  const columns: ColumnsType<HistoryRecord> = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (text) => (
        <Space>
          <FileTextOutlined />
          {text}
        </Space>
      ),
    },
    {
      title: '上传时间',
      dataIndex: 'upload_time',
      key: 'upload_time',
      sorter: (a, b) => dayjs(a.upload_time).unix() - dayjs(b.upload_time).unix(),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => getStatusTag(status),
      filters: [
        { text: '检查完成', value: 'completed' },
        { text: '检查失败', value: 'failed' },
        { text: '处理中', value: 'processing' },
      ],
      onFilter: (value, record) => record.status === value,
    },
    {
      title: '合规评分',
      dataIndex: 'compliance_score',
      key: 'compliance_score',
      render: (score) => (
        <span style={{ color: getScoreColor(score) }}>
          {score > 0 ? `${score}/100` : '-'}
        </span>
      ),
      sorter: (a, b) => a.compliance_score - b.compliance_score,
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size) => `${size}MB`,
      sorter: (a, b) => a.file_size - b.file_size,
    },
    {
      title: '问题数量',
      dataIndex: 'issues_count',
      key: 'issues_count',
      render: (count) => (count > 0 ? count : '-'),
      sorter: (a, b) => a.issues_count - b.issues_count,
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => handleViewDetails(record)}
            disabled={record.status !== 'completed'}
          >
            查看详情
          </Button>
          <Button
            size="small"
            icon={<DownloadOutlined />}
            disabled={record.status !== 'completed'}
          >
            下载报告
          </Button>
        </Space>
      ),
    },
  ];

  const getIssueColor = (type: string) => {
    switch (type) {
      case 'error':
        return 'error';
      case 'warning':
        return 'warning';
      default:
        return 'processing';
    }
  };

  return (
    <div>
      <Title level={2} style={{ marginBottom: 24 }}>
        检查历史
      </Title>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Input
            placeholder="搜索文件名"
            prefix={<SearchOutlined />}
            value={filters.filename}
            onChange={(e) => setFilters({ ...filters, filename: e.target.value })}
            style={{ width: 200 }}
          />
          <Select
            placeholder="选择状态"
            value={filters.status}
            onChange={(value) => setFilters({ ...filters, status: value })}
            style={{ width: 120 }}
            allowClear
          >
            <Option value="completed">检查完成</Option>
            <Option value="failed">检查失败</Option>
            <Option value="processing">处理中</Option>
          </Select>
          <RangePicker
            value={filters.dateRange}
            onChange={(dates) => setFilters({ ...filters, dateRange: dates })}
          />
          <Button type="primary" icon={<SearchOutlined />}>
            搜索
          </Button>
        </Space>
      </Card>

      <Card>
        <Table
          columns={columns}
          dataSource={data}
          rowKey="id"
          loading={loading}
          pagination={{
            total: data.length,
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      <Modal
        title="检查详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>,
          <Button key="download" type="primary" icon={<DownloadOutlined />}>
            下载报告
          </Button>,
        ]}
        width={800}
      >
        {selectedRecord && (
          <div>
            <Descriptions bordered column={2} style={{ marginBottom: 24 }}>
              <Descriptions.Item label="文件名">
                {selectedRecord.filename}
              </Descriptions.Item>
              <Descriptions.Item label="上传时间">
                {selectedRecord.upload_time}
              </Descriptions.Item>
              <Descriptions.Item label="文件大小">
                {selectedRecord.file_size}MB
              </Descriptions.Item>
              <Descriptions.Item label="状态">
                {getStatusTag(selectedRecord.status)}
              </Descriptions.Item>
              <Descriptions.Item label="合规评分" span={2}>
                <Progress
                  percent={selectedRecord.compliance_score}
                  strokeColor={getScoreColor(selectedRecord.compliance_score)}
                  style={{ width: 200 }}
                />
              </Descriptions.Item>
            </Descriptions>

            {selectedRecord.details && (
              <div>
                <Title level={5}>检查摘要</Title>
                <p>{selectedRecord.details.summary}</p>

                <Title level={5}>问题详情</Title>
                <List
                  itemLayout="vertical"
                  dataSource={selectedRecord.details.issues}
                  renderItem={(issue, index) => (
                    <List.Item key={index}>
                      <List.Item.Meta
                        title={
                          <Space>
                            {issue.description}
                            <Tag color={getIssueColor(issue.type)}>
                              {issue.category}
                            </Tag>
                            {issue.page && (
                              <Tag color="blue">第{issue.page}页</Tag>
                            )}
                          </Space>
                        }
                        description={issue.suggestion}
                      />
                    </List.Item>
                  )}
                />
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default History;
































