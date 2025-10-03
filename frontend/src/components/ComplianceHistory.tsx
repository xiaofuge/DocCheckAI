import React, { useState, useEffect } from 'react';
import { Table, Card, Button, Space, Tag, Modal, List, Typography } from 'antd';
import { EyeOutlined, ReloadOutlined } from '@ant-design/icons';
import { complianceAPI, ComplianceCheck, ComplianceCheckResult } from '../services/api';
import { ColumnsType } from 'antd/es/table';

const { Title, Paragraph, Text } = Typography;

interface ComplianceHistoryProps {
  refreshTrigger?: number;
}

const ComplianceHistory: React.FC<ComplianceHistoryProps> = ({ refreshTrigger }) => {
  const [checks, setChecks] = useState<ComplianceCheck[]>([]);
  const [loading, setLoading] = useState(false);
  const [detailVisible, setDetailVisible] = useState(false);
  const [selectedCheck, setSelectedCheck] = useState<ComplianceCheckResult | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadChecks = async () => {
    setLoading(true);
    try {
      const response = await complianceAPI.listChecks();
      const data = response as unknown as ComplianceCheck[];
      setChecks(data);
    } catch (error) {
      console.error('Load checks error:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadChecks();
  }, [refreshTrigger]);

  const handleViewDetail = async (checkId: string) => {
    setDetailLoading(true);
    try {
      const response = await complianceAPI.getCheck(checkId);
      const detail = response as unknown as ComplianceCheckResult;
      setSelectedCheck(detail);
      setDetailVisible(true);
    } catch (error) {
      console.error('Load check detail error:', error);
    } finally {
      setDetailLoading(false);
    }
  };

  const getStatusTag = (status: string) => {
    const statusMap: { [key: string]: { color: string; text: string } } = {
      completed: { color: 'green', text: '已完成' },
      pending: { color: 'blue', text: '进行中' },
      error: { color: 'red', text: '检查失败' }
    };
    
    const statusInfo = statusMap[status] || { color: 'default', text: status };
    return <Tag color={statusInfo.color}>{statusInfo.text}</Tag>;
  };

  const getIssueTag = (level: string) => {
    const tagProps = {
      high: { color: 'red', text: '高风险' },
      medium: { color: 'orange', text: '中风险' },
      low: { color: 'blue', text: '低风险' }
    };
    const props = tagProps[level as keyof typeof tagProps] || { color: 'default', text: level };
    return <Tag color={props.color}>{props.text}</Tag>;
  };

  const columns: ColumnsType<ComplianceCheck> = [
    {
      title: '检查ID',
      dataIndex: 'id',
      key: 'id',
      width: 200,
      render: (text: string) => <Text code>{text.substring(0, 20)}...</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status),
    },
    {
      title: '问题数量',
      dataIndex: 'issues_count',
      key: 'issues_count',
      render: (count: number) => count || 0,
    },
    {
      title: '检查摘要',
      dataIndex: 'summary',
      key: 'summary',
      ellipsis: true,
      render: (text: string) => text || '暂无摘要',
    },
    {
      title: '检查时间',
      dataIndex: 'check_time',
      key: 'check_time',
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record: ComplianceCheck) => (
        <Button
          type="link"
          icon={<EyeOutlined />}
          onClick={() => handleViewDetail(record.id)}
          loading={detailLoading}
        >
          查看详情
        </Button>
      ),
    },
  ];

  return (
    <>
      <Card
        title="检查历史"
        extra={
          <Button 
            icon={<ReloadOutlined />} 
            onClick={loadChecks}
            loading={loading}
          >
            刷新
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={checks}
          rowKey="id"
          loading={loading}
          pagination={{
            total: checks.length,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条检查记录`,
          }}
        />
      </Card>

      <Modal
        title="检查详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailVisible(false)}>
            关闭
          </Button>
        ]}
        width={900}
      >
        {selectedCheck && (
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            <div>
              <Title level={5}>基本信息</Title>
              <Paragraph>
                <Text strong>检查ID: </Text>
                <Text code>{selectedCheck.check_id}</Text>
              </Paragraph>
              <Paragraph>
                <Text strong>检查时间: </Text>
                <Text>{new Date(selectedCheck.check_time).toLocaleString('zh-CN')}</Text>
              </Paragraph>
              <Paragraph>
                <Text strong>状态: </Text>
                {getStatusTag(selectedCheck.status || 'pending')}
              </Paragraph>
            </div>

            <div>
              <Title level={5}>检查摘要</Title>
              <Paragraph style={{ 
                background: '#f6f8fa', 
                padding: 12, 
                borderRadius: 6,
                border: '1px solid #d0d7de'
              }}>
                {selectedCheck.summary}
              </Paragraph>
            </div>

            {selectedCheck.issues.length > 0 && (
              <div>
                <Title level={5}>问题详情 ({selectedCheck.issues.length})</Title>
                <List
                  dataSource={selectedCheck.issues}
                  renderItem={(issue, index) => (
                    <List.Item key={index}>
                      <List.Item.Meta
                        title={
                          <Space>
                            <span>{issue.category}</span>
                            {getIssueTag(issue.level)}
                          </Space>
                        }
                        description={
                          <div>
                            <Paragraph>{issue.description}</Paragraph>
                            {issue.regulation_reference && (
                              <Text type="secondary">
                                相关法规: {issue.regulation_reference}
                              </Text>
                            )}
                            {issue.suggestion && (
                              <div style={{ marginTop: 8 }}>
                                <Text strong>建议: </Text>
                                <Text>{issue.suggestion}</Text>
                              </div>
                            )}
                          </div>
                        }
                      />
                    </List.Item>
                  )}
                />
              </div>
            )}
          </Space>
        )}
      </Modal>
    </>
  );
};

export default ComplianceHistory;





