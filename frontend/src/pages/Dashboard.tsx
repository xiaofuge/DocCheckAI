import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Statistic, List, Typography, Spin } from 'antd';
import {
  FileTextOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';

const { Title } = Typography;

interface DashboardStats {
  total_checks: number;
  passed_checks: number;
  failed_checks: number;
  pending_checks: number;
}

interface RecentCheck {
  id: string;
  filename: string;
  status: string;
  created_at: string;
  compliance_score: number;
}

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats>({
    total_checks: 0,
    passed_checks: 0,
    failed_checks: 0,
    pending_checks: 0,
  });
  const [recentChecks, setRecentChecks] = useState<RecentCheck[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      // 模拟数据，实际应该调用API
      setTimeout(() => {
        setStats({
          total_checks: 156,
          passed_checks: 132,
          failed_checks: 18,
          pending_checks: 6,
        });
        setRecentChecks([
          {
            id: '1',
            filename: '产品说明书_v2.3.pdf',
            status: 'completed',
            created_at: '2024-01-15 14:30:00',
            compliance_score: 85,
          },
          {
            id: '2',
            filename: '技术规格书_final.pdf',
            status: 'completed',
            created_at: '2024-01-15 13:45:00',
            compliance_score: 92,
          },
          {
            id: '3',
            filename: '用户手册_draft.pdf',
            status: 'failed',
            created_at: '2024-01-15 12:20:00',
            compliance_score: 45,
          },
        ]);
        setLoading(false);
      }, 1000);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'failed':
        return <ExclamationCircleOutlined style={{ color: '#ff4d4f' }} />;
      default:
        return <ClockCircleOutlined style={{ color: '#faad14' }} />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed':
        return '检查完成';
      case 'failed':
        return '检查失败';
      default:
        return '处理中';
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '100px 0' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <Title level={2} style={{ marginBottom: 24 }}>
        系统概览
      </Title>
      
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总检查数"
              value={stats.total_checks}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="通过检查"
              value={stats.passed_checks}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="失败检查"
              value={stats.failed_checks}
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="处理中"
              value={stats.pending_checks}
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="最近检查记录" style={{ marginBottom: 24 }}>
        <List
          itemLayout="horizontal"
          dataSource={recentChecks}
          renderItem={(item) => (
            <List.Item>
              <List.Item.Meta
                avatar={getStatusIcon(item.status)}
                title={item.filename}
                description={`${item.created_at} | 合规评分: ${item.compliance_score}%`}
              />
              <div>{getStatusText(item.status)}</div>
            </List.Item>
          )}
        />
      </Card>
    </div>
  );
};

export default Dashboard;



